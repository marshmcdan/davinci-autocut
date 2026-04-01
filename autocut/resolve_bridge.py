from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from autocut.models import AudioMode, OutputSnapshot, PlannedSlice, Settings, SnapshotClip, SourceClip, SourceMode, TrackSnapshot


DJI_RE = re.compile(r"(?:^|[^0-9])(\d{14})_(\d{3,6})(?:[^0-9]|$)")


@dataclass(slots=True)
class ApplyResult:
    output_video_track_index: int
    output_audio_track_index: int | None
    appended_count: int
    warnings: list[str]
    timeline_start_frame: int
    applied_mode: str
    fallback_timeline_name: str | None = None


class ResolveBridge:
    MODULE_PATHS = (
        "/Library/Application Support/Blackmagic Design/DaVinci Resolve/Developer/Scripting/Modules",
        r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting\Modules",
    )

    def __init__(self) -> None:
        self.resolve = None
        self.project = None
        self.timeline = None
        self.media_pool = None
        self._folder_lookup: dict[str, Any] = {}

    def refresh(self) -> None:
        self._bootstrap_module_path()
        import DaVinciResolveScript as dvr_script

        resolve = dvr_script.scriptapp("Resolve")
        if not resolve:
            raise RuntimeError("Could not connect to the Resolve scripting API.")

        project_manager = resolve.GetProjectManager()
        project = project_manager.GetCurrentProject()
        if not project:
            raise RuntimeError("No Resolve project is currently open.")

        timeline = project.GetCurrentTimeline()
        if not timeline:
            raise RuntimeError("No current timeline is selected in Resolve.")

        self.resolve = resolve
        self.project = project
        self.timeline = timeline
        self.media_pool = project.GetMediaPool()
        self._folder_lookup.clear()

    def get_fps(self) -> float:
        self._require_ready()
        fps = self.timeline.GetSetting("timelineFrameRate") or self.timeline.GetSetting("frameRate")
        try:
            return float(str(fps).replace(" DF", ""))
        except Exception as exc:
            raise RuntimeError("Unable to read the timeline frame rate.") from exc

    def timeline_name(self) -> str:
        self._require_ready()
        return str(self.timeline.GetName() or "Current Timeline")

    def list_video_tracks(self) -> list[tuple[int, str]]:
        self._require_ready()
        total = int(self.timeline.GetTrackCount("video") or 0)
        tracks: list[tuple[int, str]] = []
        for index in range(1, total + 1):
            name = self.timeline.GetTrackName("video", index) or f"Video {index}"
            tracks.append((index, str(name)))
        return tracks

    def list_media_folders(self) -> list[str]:
        self._require_ready()
        root = self.media_pool.GetRootFolder()
        output: list[str] = []
        self._walk_folders(root, "", output)
        return output

    def collect_source_clips(self, settings: Settings, fps: float) -> list[SourceClip]:
        self._require_ready()
        if settings.source_mode == SourceMode.TIMELINE:
            return self._collect_from_timeline(settings.source_track_index)
        folder = self._folder_lookup.get(settings.source_folder_path)
        if not folder:
            raise RuntimeError("Select a Media Pool folder before previewing or applying.")
        return self._collect_from_folder(folder, fps)

    def apply_plan(self, plan_slices: list[PlannedSlice], settings: Settings) -> ApplyResult:
        self._require_ready()
        warnings: list[str] = []
        timeline_start_frame = int(self.timeline.GetStartFrame() or 0)
        output_video_index = self._ensure_named_track("video", settings.output_video_track_name)
        output_audio_index: int | None = None
        if settings.audio_mode == AudioMode.LINKED:
            output_audio_index = self._ensure_named_track("audio", settings.output_audio_track_name, "stereo")

        self._clear_track("video", output_video_index)
        if output_audio_index is not None:
            self._clear_track("audio", output_audio_index)

        clip_infos: list[dict[str, Any]] = []
        for item in plan_slices:
            clip_info = {
                "mediaPoolItem": item.media_pool_item,
                "startFrame": int(item.start_frame),
                "endFrame": int(item.end_frame),
                "recordFrame": int(timeline_start_frame + item.record_frame),
                "trackIndex": int(output_video_index),
            }
            if settings.audio_mode == AudioMode.VIDEO_ONLY:
                clip_info["mediaType"] = 1
            elif output_audio_index is not None:
                clip_info["audioTrackIndex"] = int(output_audio_index)
            clip_infos.append(clip_info)

        appended = self.media_pool.AppendToTimeline(clip_infos)
        if not appended and settings.audio_mode == AudioMode.LINKED:
            fallback_infos = []
            for info in clip_infos:
                fallback = dict(info)
                fallback.pop("audioTrackIndex", None)
                fallback_infos.append(fallback)
            appended = self.media_pool.AppendToTimeline(fallback_infos)
            if appended:
                warnings.append("Resolve ignored explicit audio output routing, so audio fell back to Resolve defaults.")

        if appended:
            try:
                appended_count = len(appended)
            except TypeError:
                appended_count = int(appended)
            return ApplyResult(
                output_video_track_index=output_video_index,
                output_audio_track_index=output_audio_index,
                appended_count=appended_count,
                warnings=warnings,
                timeline_start_frame=timeline_start_frame,
                applied_mode="current_timeline",
            )

        fallback_timeline_name = self._build_fallback_timeline_name()
        create_infos = [
            {
                "mediaPoolItem": item.media_pool_item,
                "startFrame": int(item.start_frame),
                "endFrame": int(item.end_frame),
                "recordFrame": int(item.record_frame),
            }
            for item in plan_slices
        ]
        created_timeline = self.media_pool.CreateTimelineFromClips(fallback_timeline_name, create_infos)
        if not created_timeline:
            simple_infos = [
                {
                    "mediaPoolItem": item.media_pool_item,
                    "startFrame": int(item.start_frame),
                    "endFrame": int(item.end_frame),
                }
                for item in plan_slices
            ]
            created_timeline = self.media_pool.CreateTimelineFromClips(fallback_timeline_name, simple_infos)

        if not created_timeline:
            sample = clip_infos[0] if clip_infos else {}
            sample_bits = ", ".join(f"{key}={value}" for key, value in sample.items() if key != "mediaPoolItem")
            raise RuntimeError(
                "Resolve failed to append the generated clips to the current timeline and also failed to create a fallback AutoCut timeline. "
                f"Sample clipInfo: {sample_bits}"
            )

        self.project.SetCurrentTimeline(created_timeline)
        warnings.append(f'Resolve rejected in-place append, so AutoCut created a new timeline named "{fallback_timeline_name}" instead.')

        return ApplyResult(
            output_video_track_index=output_video_index,
            output_audio_track_index=output_audio_index,
            appended_count=len(plan_slices),
            warnings=warnings,
            timeline_start_frame=timeline_start_frame,
            applied_mode="new_timeline",
            fallback_timeline_name=fallback_timeline_name,
        )

    def capture_output_snapshot(self, output_video_track_name: str, output_audio_track_name: str) -> OutputSnapshot:
        self._require_ready()
        video = self._capture_track_snapshot("video", output_video_track_name)
        audio = self._capture_track_snapshot("audio", output_audio_track_name)
        return OutputSnapshot(
            timeline_name=self.timeline_name(),
            video=video,
            audio=audio,
        )

    def restore_output_snapshot(self, snapshot: OutputSnapshot) -> list[str]:
        self._require_ready()
        warnings: list[str] = []
        self._restore_track_snapshot(snapshot.video)
        if snapshot.audio is not None:
            try:
                self._restore_track_snapshot(snapshot.audio)
            except RuntimeError as exc:
                warnings.append(str(exc))
        return warnings

    def _bootstrap_module_path(self) -> None:
        for path in self.MODULE_PATHS:
            if os.path.exists(path) and path not in sys.path:
                sys.path.append(path)

    def _require_ready(self) -> None:
        if not all([self.resolve, self.project, self.timeline, self.media_pool]):
            raise RuntimeError("Resolve is not connected yet.")

    def _walk_folders(self, folder: Any, prefix: str, output: list[str]) -> None:
        name = str(folder.GetName() or "Root")
        display = f"{prefix}/{name}" if prefix else name
        self._folder_lookup[display] = folder
        output.append(display)
        subfolders = folder.GetSubFolderList() or []
        subfolders = sorted(subfolders, key=lambda item: str(item.GetName() or "").lower())
        for child in subfolders:
            self._walk_folders(child, display, output)

    def _capture_track_snapshot(self, track_type: str, track_name: str) -> TrackSnapshot:
        track_index = self._get_track_index_by_name(track_type, track_name)
        existed = track_index is not None
        audio_subtype = None
        if track_type == "audio" and track_index is not None:
            audio_subtype = str(self.timeline.GetTrackSubType("audio", track_index) or "stereo")

        clips: list[SnapshotClip] = []
        if track_index is not None:
            for item in self.timeline.GetItemListInTrack(track_type, track_index) or []:
                media_pool_item = item.GetMediaPoolItem()
                if media_pool_item is None:
                    continue
                start_frame = int(item.GetSourceStartFrame())
                end_frame = int(item.GetSourceEndFrame())
                if end_frame <= start_frame:
                    continue
                record_frame = int(round(item.GetStart(False)))
                clips.append(
                    SnapshotClip(
                        media_pool_item=media_pool_item,
                        start_frame=start_frame,
                        end_frame=end_frame,
                        record_frame=record_frame,
                        track_type=track_type,
                        track_index=track_index,
                        clip_name=self._safe_timeline_item_name(item),
                    )
                )

        return TrackSnapshot(
            track_type=track_type,
            track_name=track_name,
            existed=existed,
            track_index=track_index,
            audio_subtype=audio_subtype,
            clips=clips,
        )

    def _restore_track_snapshot(self, snapshot: TrackSnapshot) -> int | None:
        track_index = self._get_track_index_by_name(snapshot.track_type, snapshot.track_name)

        if not snapshot.existed and not snapshot.clips:
            if track_index is not None:
                self._clear_track(snapshot.track_type, track_index)
                ok = self.timeline.DeleteTrack(snapshot.track_type, track_index)
                if not ok:
                    raise RuntimeError(f'Could not delete AutoCut {snapshot.track_type} track "{snapshot.track_name}" during undo.')
            return None

        if track_index is None:
            if snapshot.track_type == "audio":
                ok = self.timeline.AddTrack("audio", snapshot.audio_subtype or "stereo")
            else:
                ok = self.timeline.AddTrack(snapshot.track_type)
            if not ok:
                raise RuntimeError(f'Could not create AutoCut {snapshot.track_type} track "{snapshot.track_name}" during restore.')
            track_index = int(self.timeline.GetTrackCount(snapshot.track_type) or 0)
            self.timeline.SetTrackName(snapshot.track_type, track_index, snapshot.track_name)
        else:
            self._clear_track(snapshot.track_type, track_index)

        if not snapshot.clips:
            return track_index

        clip_infos: list[dict[str, Any]] = []
        for clip in snapshot.clips:
            clip_infos.append(
                {
                    "mediaPoolItem": clip.media_pool_item,
                    "startFrame": int(clip.start_frame),
                    "endFrame": int(clip.end_frame),
                    "recordFrame": int(clip.record_frame),
                    "trackIndex": int(track_index),
                    "mediaType": 1 if snapshot.track_type == "video" else 2,
                }
            )

        appended = self.media_pool.AppendToTimeline(clip_infos)
        if not appended:
            raise RuntimeError(f'Could not restore AutoCut {snapshot.track_type} track "{snapshot.track_name}".')
        return track_index

    def _get_track_index_by_name(self, track_type: str, track_name: str) -> int | None:
        if not track_name:
            return None
        total = int(self.timeline.GetTrackCount(track_type) or 0)
        for index in range(1, total + 1):
            current_name = self.timeline.GetTrackName(track_type, index) or ""
            if str(current_name) == track_name:
                return index
        return None

    def _collect_from_timeline(self, track_index: int) -> list[SourceClip]:
        items = self.timeline.GetItemListInTrack("video", int(track_index)) or []
        clips: list[SourceClip] = []
        for idx, item in enumerate(items):
            media_pool_item = item.GetMediaPoolItem()
            if media_pool_item is None:
                continue
            source_start = int(item.GetSourceStartFrame())
            source_end = int(item.GetSourceEndFrame())

            if source_end <= source_start:
                duration = int(round(item.GetDuration(False)))
                source_start = int(round(item.GetLeftOffset(False)))
                source_end = source_start + duration
            if source_end <= source_start:
                continue
            name = self._safe_timeline_item_name(item)
            sort_key = (extract_dji_key(name), float(item.GetStart(False)), idx)
            clips.append(
                SourceClip(
                    source_id=f"timeline:{track_index}:{idx}:{name}",
                    name=name or f"Timeline Clip {idx + 1}",
                    media_pool_item=media_pool_item,
                    source_start_frame=source_start,
                    source_end_frame=source_end,
                    sort_key=sort_key,
                    origin=f"timeline:{track_index}",
                )
            )
        return sorted(clips, key=lambda clip: clip.sort_key)

    def _collect_from_folder(self, folder: Any, fps: float) -> list[SourceClip]:
        clips: list[SourceClip] = []
        for folder_path, media_pool_item in self._iter_folder_clips(folder, "", folder.GetName() or "Root"):
            props = media_pool_item.GetClipProperty() or {}
            if not self._has_video(props):
                continue
            try:
                source_start, source_end = self._media_pool_item_span(media_pool_item, props, fps)
            except RuntimeError:
                continue
            if source_end <= source_start:
                continue
            name = str(media_pool_item.GetName() or Path(str(props.get("File Path") or "")).name or "Clip")
            sort_key = (extract_dji_key(name), name.lower(), folder_path.lower())
            clips.append(
                SourceClip(
                    source_id=f"folder:{folder_path}:{media_pool_item.GetMediaId()}",
                    name=name,
                    media_pool_item=media_pool_item,
                    source_start_frame=source_start,
                    source_end_frame=source_end,
                    sort_key=sort_key,
                    origin=f"folder:{folder_path}",
                )
            )
        return sorted(clips, key=lambda clip: clip.sort_key)

    def _iter_folder_clips(self, folder: Any, prefix: str, current_name: str):
        display = f"{prefix}/{current_name}" if prefix else str(current_name)
        for clip in folder.GetClipList() or []:
            yield display, clip
        for child in folder.GetSubFolderList() or []:
            child_name = str(child.GetName() or "Folder")
            yield from self._iter_folder_clips(child, display, child_name)

    def _has_video(self, props: dict[str, Any]) -> bool:
        for key in ("Video Codec", "Video Codec Name", "Type"):
            value = str(props.get(key) or "").strip()
            if value and value.lower() not in {"none", "audio"}:
                return True
        return False

    def _media_pool_item_span(self, item: Any, props: dict[str, Any], fps: float) -> tuple[int, int]:
        marks = item.GetMarkInOut() or {}
        video_marks = marks.get("video") or marks.get("all") or {}
        mark_in = parse_frame_value(video_marks.get("in"), fps)
        mark_out = parse_frame_value(video_marks.get("out"), fps)
        if mark_in is not None and mark_out is not None and mark_out > mark_in:
            return int(mark_in), int(mark_out) + 1

        for key in ("Frames", "Frame Count", "Number of Frames", "Duration Frames"):
            value = parse_frame_value(props.get(key), fps)
            if value and value > 0:
                return 0, int(value)
        for key in ("Duration", "Source Duration", "Duration TC", "Clip Duration"):
            value = parse_frame_value(props.get(key), fps)
            if value and value > 0:
                return 0, int(value)
        raise RuntimeError(f'Could not read a usable duration for Media Pool clip "{item.GetName()}".')

    def _ensure_named_track(self, track_type: str, track_name: str, audio_type: str | None = None) -> int:
        existing = self._get_track_index_by_name(track_type, track_name)
        if existing is not None:
            return existing

        if track_type == "audio":
            ok = self.timeline.AddTrack("audio", audio_type or "stereo")
        else:
            ok = self.timeline.AddTrack(track_type)
        if not ok:
            raise RuntimeError(f"Resolve could not create the {track_type} output track.")

        index = int(self.timeline.GetTrackCount(track_type) or 0)
        self.timeline.SetTrackName(track_type, index, track_name)
        return index

    def _clear_track(self, track_type: str, track_index: int) -> None:
        if self.timeline.GetIsTrackLocked(track_type, track_index):
            self.timeline.SetTrackLock(track_type, track_index, False)
        items = self.timeline.GetItemListInTrack(track_type, track_index) or []
        if items:
            ok = self.timeline.DeleteClips(items, False)
            if not ok:
                raise RuntimeError(f"Resolve could not clear {track_type} track {track_index}.")

    def _build_fallback_timeline_name(self) -> str:
        source_name = str(self.timeline.GetName() or "Timeline").strip() or "Timeline"
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        return f"AutoCut {source_name} {stamp}"

    def _safe_timeline_item_name(self, timeline_item: Any) -> str:
        try:
            value = timeline_item.GetName()
            if value:
                return str(value)
        except Exception:
            pass

        try:
            media_pool_item = timeline_item.GetMediaPoolItem()
            if media_pool_item:
                name = media_pool_item.GetName()
                if name:
                    return str(name)
                props = media_pool_item.GetClipProperty() or {}
                for key in ("File Name", "Filename", "FileName", "File Path", "Clip Name", "Name"):
                    value = props.get(key)
                    if value:
                        return str(value)
        except Exception:
            pass

        return ""


def extract_dji_key(name_str: str) -> tuple[int, int]:
    if not name_str:
        return (10**18, 10**12)
    match = DJI_RE.search(name_str)
    if not match:
        return (10**18, 10**12)
    return int(match.group(1)), int(match.group(2))


def parse_frame_value(value: Any, fps: float) -> int | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(round(float(text.replace(",", ""))))
    except ValueError:
        pass

    tc_match = re.fullmatch(r"(\d+):(\d+):(\d+):(\d+)", text)
    if tc_match:
        hours, minutes, seconds, frames = (int(group) for group in tc_match.groups())
        total_seconds = hours * 3600 + minutes * 60 + seconds
        return int(round(total_seconds * fps + frames))

    digits = re.sub(r"[^\d.]", "", text)
    if digits:
        try:
            return int(round(float(digits)))
        except ValueError:
            return None
    return None
