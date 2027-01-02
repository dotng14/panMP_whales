import { useEffect, useRef, useState, useCallback, useId, useMemo } from 'react';
import { API_BASE } from '../../api/base';
import type { RepeatOverlay, SpectrogramViewerProps } from './types';
import { announcePlayback, subscribeToPlayback } from '../../utils/audioCoordinator';
import { fetchSongStructure, type SongStructure } from '../../api/songStructure';
import { fetchDictionaryPlacements, type Placement } from '../../api/catalog';
import { SPEC_TARGET_H, SpectrogramCanvas } from './SpectrogramCanvas';
import { ColorScaleBar } from './ColorScaleBar';
import { PlayButton } from './PlayButton';
import { YAxis } from './YAxis';
import { CLOCK_ROW_H, XAxis, XAXIS_H } from './XAxis';
import { parseRecordingWhen } from '../../lib/recordingWhen';
import { ScaleControls } from './ScaleControls';
import { HorizontalScrollbar } from './HorizontalScrollbar';
import { useSpectrogramScale, type SpectrogramScale } from './useSpectrogramScale';
import {
  ATOM_LANES,
  buildAtomLane,
  buildLanes,
  LANE_ORDER,
  mergeAdjacent,
  SongStructureLaneLabels,
  SongStructureLanes,
  secToCol,
  type LaneName,
  type LaneSeg,
} from './SongStructureLanes';

const ALL_LINES_VISIBLE: Record<LaneName, boolean> = { motif: true, phrase: true, theme: true, song: true, atom: true };

export function SpectrogramViewer({
  magnitude,
  magnitudeIsUint8 = false,
  freqBins,
  timeCols,
  title,
  brightness = 1.0,
  normMax,
  audioDurationSec,
  jobId,
  freqLo,
  freqHi,
  analysis,
  scale: sharedScale,
  highlightedRange = null,
  repeats = null,
  onInteractTime,
  pendingSeek = null,
}: SpectrogramViewerProps & {
  scale?: SpectrogramScale;
  /** Column range to outline and scroll into view (e.g. the repeat chunk being reviewed). */
  highlightedRange?: { startCol: number; endCol: number } | null;
  /** Called when the user interacts with a time in this recording (for viewing history). */
  onInteractTime?: (timeSec: number, context?: string) => void;
  /** External seek target (e.g. chosen from History); jumps playhead + scroll here. */
  pendingSeek?: { timeSec: number; nonce: number } | null;
}) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const lineRef = useRef<HTMLDivElement>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const gainRef = useRef<GainNode | null>(null);
  const rafRef = useRef<number | null>(null);
  const playerId = `original-${useId()}`;
  const [playing, setPlaying] = useState(false);
  const [volume, setVolume] = useState(8); // default 8x gain
  const [followPlayhead, setFollowPlayhead] = useState(true);
  const followPlayheadRef = useRef(true);
  const overlayChosen = analysis !== undefined;
  const dictionaryId = analysis?.dictionary?.id;
  const csvId = analysis?.csv?.id;
  const overlayKey = `${jobId ?? ''}:${overlayChosen}:${dictionaryId ?? ''}:${csvId ?? ''}`;

  const [songStructureState, setSongStructureState] = useState<{
    key: string;
    data: SongStructure | null;
  }>({ key: '', data: null });
  /** MP placements of the chosen dictionary (atom lane); null when no dictionary is shown. */
  const [placementsState, setPlacementsState] = useState<{
    key: string;
    data: Placement[] | null;
  }>({ key: '', data: null });
  const [songNavState, setSongNavState] = useState<{
    key: string;
    index: number;
    active: boolean;
  }>({ key: '', index: 0, active: true });
  /** Clicked lane segment (or cleared); drawn on the lanes themselves. */
  const [laneHighlightState, setLaneHighlightState] = useState<{
    key: string;
    range: { startCol: number; endCol: number } | null;
  }>({ key: '', range: null });

  const songStructure = songStructureState.key === overlayKey ? songStructureState.data : null;
  const placements = placementsState.key === overlayKey ? placementsState.data : null;
  const songIndex = songNavState.key === overlayKey ? songNavState.index : 0;
  const songNavActive = songNavState.key === overlayKey ? songNavState.active : !pendingSeek;
  const laneHighlight = laneHighlightState.key === overlayKey ? laneHighlightState.range : null;

  /** Per-category show/hide for the boundary lines drawn on the spectrogram itself. */
  const [lineVisibility, setLineVisibility] = useState<Record<LaneName, boolean>>(ALL_LINES_VISIBLE);
  const toggleLineVisibility = useCallback((name: LaneName) => {
    setLineVisibility(v => ({ ...v, [name]: !v[name] }));
  }, []);

  // Fall back to private scale state when no shared one is supplied (e.g. mock mode).
  const ownScale = useSpectrogramScale({ audioDurationSec, freqLo, freqHi });
  const scale = sharedScale ?? ownScale;
  const { pxPerSec, maxFreqHz, hasFreqRange, freqCropFraction } = scale;

  // Fetch the overlays for this job: a catalog dictionary's placements and/or
  // a catalog CSV's song structure, or (no choice made) the CSV named after
  // the WAV. Independent of the GPL pipeline, so a missing CSV (404) just shows nothing.
  useEffect(() => {
    if (!jobId) return;
    let cancelled = false;
    if (dictionaryId !== undefined) {
      fetchDictionaryPlacements(dictionaryId)
        .then(data => { if (!cancelled) setPlacementsState({ key: overlayKey, data: data.placements }); })
        .catch(() => { if (!cancelled) setPlacementsState({ key: overlayKey, data: null }); });
    }
    if (!overlayChosen || csvId !== undefined || dictionaryId === undefined) {
      fetchSongStructure(jobId, csvId)
        .then(data => { if (!cancelled) setSongStructureState({ key: overlayKey, data }); })
        .catch(() => { if (!cancelled) setSongStructureState({ key: overlayKey, data: null }); });
    }
    return () => {
      cancelled = true;
    };
  }, [jobId, overlayChosen, dictionaryId, csvId, overlayKey]);

  // Flatten every template's chunks into one draw list colored by template; later
  // templates are appended last so they paint on top where chunks overlap. Color
  // follows the template's (stable) number so it matches across rebuilds/reorders.
  const repeatOverlays = useMemo<RepeatOverlay[]>(() => {
    if (!repeats) return [];
    const overlays: RepeatOverlay[] = [];
    repeats.templates.forEach(template => {
      template.chunks.forEach(chunk => {
        if (chunk.sourceEndCol <= chunk.sourceStartCol) return;
        overlays.push({
          templateIndex: Math.max(0, template.templateNumber - 1),
          templateNumber: template.templateNumber,
          chunkId: chunk.id,
          startCol: chunk.sourceStartCol,
          endCol: chunk.sourceEndCol,
        });
      });
    });
    return overlays;
  }, [repeats]);

  const spectrogramH = SPEC_TARGET_H;

  // Real start time comes from the WAV stem (``title``); null if it carries no full date + time.
  const recordingStart = useMemo(() => {
    const start = parseRecordingWhen(title ?? '').start;
    return start && start.length === 19 ? start : null;
  }, [title]);
  const recordingStartMs = recordingStart ? Date.parse(`${recordingStart.replace(' ', 'T')}Z`) : null;
  const showClock = recordingStartMs !== null && !!audioDurationSec;

  // Horizontal zoom: canvas/x-axis CSS width derived from the pixels-per-second setting.
  const displayWidth = useMemo(
    () => (audioDurationSec ? Math.max(1, Math.round(audioDurationSec * pxPerSec)) : timeCols),
    [audioDurationSec, pxPerSec, timeCols],
  );

  // Vertical zoom: freqCropFraction of the full range is shown, stretched to fill spectrogramH.
  const canvasDisplayHeight = spectrogramH / freqCropFraction;

  // When the horizontal zoom changes, keep the time at the viewport center anchored
  // and re-position the playhead so the view doesn't jump to an unrelated spot.
  const prevDisplayWidthRef = useRef(displayWidth);
  useEffect(() => {
    const prev = prevDisplayWidthRef.current;
    prevDisplayWidthRef.current = displayWidth;
    const el = scrollRef.current;
    if (!el || prev === displayWidth || prev <= 0) return;
    const scale = displayWidth / prev;
    el.scrollLeft = (el.scrollLeft + el.clientWidth / 2) * scale - el.clientWidth / 2;
    const audio = audioRef.current;
    const line = lineRef.current;
    if (audio && line && audioDurationSec) {
      line.style.transform = `translateX(${(audio.currentTime / audioDurationSec) * displayWidth}px)`;
    }
  }, [displayWidth, audioDurationSec]);

  // Horizontal scroll wheel handler
  useEffect(() => {
    const el = scrollRef.current;
    if (!el) return;
    const handler = (e: WheelEvent) => {
      e.preventDefault();
      el.scrollLeft += e.deltaY + e.deltaX;
    };
    el.addEventListener('wheel', handler, { passive: false });
    return () => el.removeEventListener('wheel', handler);
  }, []);

  // Create audio element + Web Audio gain node when jobId is available
  useEffect(() => {
    if (!jobId) return;
    const audio = new Audio(`${API_BASE}/api/jobs/${jobId}/audio`);
    audio.preload = 'metadata';
    audio.crossOrigin = 'anonymous';
    audioRef.current = audio;

    const ctx = new AudioContext();
    const source = ctx.createMediaElementSource(audio);
    const gain = ctx.createGain();
    gain.gain.value = volume;
    source.connect(gain);
    gain.connect(ctx.destination);
    gainRef.current = gain;

    const onEnded = () => {
      setPlaying(false);
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current);
    };
    audio.addEventListener('ended', onEnded);
    return () => {
      audio.removeEventListener('ended', onEnded);
      audio.pause();
      ctx.close();
      audioRef.current = null;
      gainRef.current = null;
    };
  }, [jobId]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => subscribeToPlayback(activePlayerId => {
    if (activePlayerId === playerId) return;
    audioRef.current?.pause();
    setPlaying(false);
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
  }), [playerId]);

  // Update gain when volume slider changes
  useEffect(() => {
    if (gainRef.current) gainRef.current.gain.value = volume;
  }, [volume]);

  const syncLine = useCallback(function tick() {
    const audio = audioRef.current;
    const el = scrollRef.current;
    const line = lineRef.current;
    if (!audio || !el || !line || !audioDurationSec) return;

    const progress = audio.currentTime / audioDurationSec;
    const canvasX = progress * displayWidth;

    // GPU-composited transform — no layout reflow on every frame.
    line.style.transform = `translateX(${canvasX}px)`;
    if (followPlayheadRef.current) {
      // Ease toward center rather than snapping — smooth camera follow.
      el.scrollLeft += (canvasX - el.clientWidth / 2 - el.scrollLeft) * 0.08;
    }

    if (!audio.paused) {
      rafRef.current = requestAnimationFrame(tick);
    }
  }, [audioDurationSec, displayWidth]);

  const handlePlayPause = useCallback(() => {
    const audio = audioRef.current;
    if (!audio) return;
    if (audio.paused) {
      announcePlayback(playerId);
      audio.play().then(() => {
        setPlaying(true);
        rafRef.current = requestAnimationFrame(syncLine);
      }).catch(err => console.error('Audio playback failed:', err));
    } else {
      audio.pause();
      setPlaying(false);
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current);
      if (Number.isFinite(audio.currentTime)) {
        onInteractTime?.(audio.currentTime, 'Paused');
      }
    }
  }, [syncLine, playerId, onInteractTime]);

  const handleColClick = useCallback((col: number) => {
    const audio = audioRef.current;
    if (!audio || !audioDurationSec) return;

    const seekSec = (col / timeCols) * audioDurationSec;
    audio.currentTime = seekSec;
    onInteractTime?.(seekSec, 'Seek');

    const el = scrollRef.current;
    const line = lineRef.current;
    if (el && line) {
      const canvasX = (seekSec / audioDurationSec) * displayWidth;
      line.style.transform = `translateX(${canvasX}px)`;
      if (followPlayheadRef.current) el.scrollLeft = canvasX - el.clientWidth / 2; // snap on seek
    }

    // Seeking only moves the playhead; playback state is left untouched so a
    // stopped viewer stays stopped when the user clicks a new section.
    if (!audio.paused && rafRef.current === null) {
      rafRef.current = requestAnimationFrame(syncLine);
    }
  }, [audioDurationSec, timeCols, displayWidth, syncLine, onInteractTime]);

  const activeSong = songStructure?.songs[songIndex] ?? null;
  const activeSongRange = useMemo(() => {
    if (!songNavActive || !activeSong || !audioDurationSec) return null;
    return {
      startCol: secToCol(activeSong.startSec, audioDurationSec, timeCols),
      endCol: secToCol(activeSong.endSec, audioDurationSec, timeCols),
    };
  }, [songNavActive, activeSong, audioDurationSec, timeCols]);

  const structureHighlight = laneHighlight ?? activeSongRange;

  // Built once per overlay/zoom change (not per toggle) and shared with the
  // lane rows below — this full-file scan is the expensive part, so toggling
  // a checkbox should only filter already-built segments, not rebuild them.
  const mergedLanes = useMemo((): Partial<Record<LaneName, LaneSeg[]>> | null => {
    if (!audioDurationSec || (!songStructure && !placements)) return null;
    const lanes: Partial<Record<LaneName, LaneSeg[]>> = {};
    if (songStructure) {
      const raw = buildLanes(
        songStructure.units, songStructure.songs, audioDurationSec, timeCols, songStructure.themes,
      );
      lanes.motif = mergeAdjacent(raw.motif);
      lanes.phrase = mergeAdjacent(raw.phrase);
      lanes.theme = mergeAdjacent(raw.theme);
      lanes.song = mergeAdjacent(raw.song);
    }
    if (placements) lanes.atom = buildAtomLane(placements, audioDurationSec, timeCols);
    return lanes;
  }, [songStructure, placements, audioDurationSec, timeCols]);
  // Song-structure lanes first, then the atom lane under them.
  const laneOrder = useMemo((): readonly LaneName[] => [
    // A CSV without phrases (the long layout) gets no phrase lane.
    ...(songStructure
      ? LANE_ORDER.filter(name => name !== 'phrase' || songStructure.units.some(u => u.phraseId !== null))
      : []),
    ...(placements ? ATOM_LANES : []),
  ], [songStructure, placements]);
  const laneSongs = songStructure?.songs ?? [];

  // Boundary markers drawn directly on the spectrogram, colored to match each
  // category's lane row; gated per-category by the toggle switches in the gutter.
  const structureLines = useMemo(() => {
    if (!mergedLanes) return [];
    const lines: { col: number; color: string }[] = [];
    for (const name of laneOrder) {
      if (!lineVisibility[name]) continue;
      for (const seg of mergedLanes[name] ?? []) {
        lines.push({ col: seg.startCol, color: seg.color });
      }
    }
    return lines;
  }, [mergedLanes, laneOrder, lineVisibility]);

  const jumpToColRange = useCallback((range: { startCol: number; endCol: number }) => {
    const el = scrollRef.current;
    if (!el || !audioDurationSec) return;
    const centerCol = (range.startCol + range.endCol) / 2;
    el.scrollTo({
      left: (centerCol / timeCols) * displayWidth - el.clientWidth / 2,
      behavior: 'smooth',
    });
    const startSec = (range.startCol / timeCols) * audioDurationSec;
    const audio = audioRef.current;
    if (audio) {
      audio.currentTime = startSec;
      const line = lineRef.current;
      if (line) {
        line.style.transform = `translateX(${(startSec / audioDurationSec) * displayWidth}px)`;
      }
    }
  }, [audioDurationSec, timeCols, displayWidth]);

  const jumpToSong = useCallback((index: number, record = true) => {
    if (!songStructure || !audioDurationSec) return;
    const song = songStructure.songs[index];
    if (!song) return;
    setSongNavState({ key: overlayKey, index, active: true });
    setLaneHighlightState({ key: overlayKey, range: null });
    const range = {
      startCol: secToCol(song.startSec, audioDurationSec, timeCols),
      endCol: secToCol(song.endSec, audioDurationSec, timeCols),
    };
    jumpToColRange(range);
    if (record) onInteractTime?.(song.startSec, `Song ${index + 1}`);
  }, [songStructure, audioDurationSec, timeCols, jumpToColRange, onInteractTime, overlayKey]);

  // Apply an external seek target (e.g. from the History menu).
  const appliedSeekNonceRef = useRef<number | null>(null);
  useEffect(() => {
    if (!pendingSeek || !audioDurationSec || timeCols <= 0) return;
    if (appliedSeekNonceRef.current === pendingSeek.nonce) return;
    appliedSeekNonceRef.current = pendingSeek.nonce;
    const clampedSec = Math.max(0, Math.min(audioDurationSec, pendingSeek.timeSec));
    const el = scrollRef.current;
    const line = lineRef.current;
    const canvasX = (clampedSec / audioDurationSec) * displayWidth;
    if (el) el.scrollLeft = Math.max(0, canvasX - el.clientWidth / 2);
    const audio = audioRef.current;
    if (audio) audio.currentTime = clampedSec;
    if (line) line.style.transform = `translateX(${canvasX}px)`;
  }, [pendingSeek, audioDurationSec, timeCols, displayWidth]);

  // Auto-jump to Song 1 when songStructure first loads so "Song 1 / N" matches the viewport.
  // Skip when an explicit pendingSeek (from History) is targeting this recording.
  const autoJumpedSongRef = useRef<SongStructure | null>(null);
  useEffect(() => {
    if (!songStructure || songStructure.songs.length === 0 || !audioDurationSec || timeCols <= 0) {
      return;
    }
    if (autoJumpedSongRef.current === songStructure) return;
    autoJumpedSongRef.current = songStructure;
    if (pendingSeek) return;
    const song = songStructure.songs[0];
    jumpToColRange({
      startCol: secToCol(song.startSec, audioDurationSec, timeCols),
      endCol: secToCol(song.endSec, audioDurationSec, timeCols),
    });
  }, [songStructure, audioDurationSec, timeCols, jumpToColRange, pendingSeek]);

  // Scroll (without moving the playhead) to an externally highlighted range.
  useEffect(() => {
    const el = scrollRef.current;
    if (!el || !highlightedRange || timeCols <= 0) return;
    const centerCol = (highlightedRange.startCol + highlightedRange.endCol) / 2;
    el.scrollTo({
      left: (centerCol / timeCols) * displayWidth - el.clientWidth / 2,
      behavior: 'smooth',
    });
    if (audioDurationSec) {
      onInteractTime?.((highlightedRange.startCol / timeCols) * audioDurationSec, 'Match');
    }
  }, [highlightedRange, timeCols, displayWidth, audioDurationSec, onInteractTime]);

  const onLaneSelect = useCallback((range: { startCol: number; endCol: number } | null) => {
    setLaneHighlightState({ key: overlayKey, range });
    setSongNavState(prev => ({ key: overlayKey, index: prev.key === overlayKey ? prev.index : 0, active: false }));
    if (range) {
      jumpToColRange(range);
      if (audioDurationSec && timeCols > 0) {
        onInteractTime?.((range.startCol / timeCols) * audioDurationSec, 'Lane');
      }
    }
  }, [jumpToColRange, audioDurationSec, timeCols, onInteractTime, overlayKey]);

  // Green line covers the spectrogram only (not the x-axis below)
  const totalH = spectrogramH;

  // Measure controls width so the right spacer mirrors it, truly centering the spectrogram
  const controlsRef = useRef<HTMLDivElement>(null);
  const [spacerW, setSpacerW] = useState(128);
  useEffect(() => {
    if (controlsRef.current) setSpacerW(controlsRef.current.offsetWidth);
  }, [jobId]);

  return (
    <div className="spectrogram-outer">
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>

        {/* Left: play controls — vertically centered with the spectrogram block */}
        <div ref={controlsRef} style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6, flexShrink: 0 }}>
          <PlayButton playing={playing} onClick={jobId ? handlePlayPause : undefined} />

          {jobId && (
            <>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, color: '#6b7280' }}>
                <span>🔈</span>
                <input
                  type="range"
                  min={1}
                  max={20}
                  step={1}
                  value={volume}
                  onChange={e => setVolume(Number(e.target.value))}
                  style={{ width: 72, accentColor: '#f59e0b' }}
                />
                <span>🔊</span>
              </div>

              <button
                onClick={() => {
                  const next = !followPlayhead;
                  followPlayheadRef.current = next;
                  setFollowPlayhead(next);
                }}
                style={{
                  fontSize: 11,
                  padding: '2px 8px',
                  borderRadius: 4,
                  border: '1px solid #d1d5db',
                  background: followPlayhead ? '#d1fae5' : '#f9fafb',
                  color: followPlayhead ? '#065f46' : '#6b7280',
                  cursor: 'pointer',
                  whiteSpace: 'nowrap',
                }}
              >
                {followPlayhead ? '🔒 Follow' : '🔓 Free scroll'}
              </button>
            </>
          )}

          <ScaleControls scale={scale} />

          {songStructure && songStructure.songs.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4, marginTop: 8 }}>
              <div style={{ display: 'flex', gap: 4 }}>
                <button
                  type="button"
                  disabled={songIndex <= 0}
                  onClick={() => jumpToSong(songIndex - 1)}
                  style={{
                    fontSize: 11,
                    padding: '3px 8px',
                    borderRadius: 4,
                    border: '1px solid #d1d5db',
                    background: songIndex <= 0 ? '#f3f4f6' : '#fff',
                    color: '#374151',
                    cursor: songIndex <= 0 ? 'default' : 'pointer',
                  }}
                >
                  ← Song
                </button>
                <button
                  type="button"
                  disabled={songIndex >= songStructure.songs.length - 1}
                  onClick={() => jumpToSong(songIndex + 1)}
                  style={{
                    fontSize: 11,
                    padding: '3px 8px',
                    borderRadius: 4,
                    border: '1px solid #d1d5db',
                    background: songIndex >= songStructure.songs.length - 1 ? '#f3f4f6' : '#fff',
                    color: '#374151',
                    cursor: songIndex >= songStructure.songs.length - 1 ? 'default' : 'pointer',
                  }}
                >
                  Song →
                </button>
              </div>
              <span style={{ fontSize: 11, color: '#4b5563', whiteSpace: 'nowrap' }}>
                Song {songStructure.songs[songIndex]?.song ?? songIndex + 1}
                {' / '}
                {songStructure.songs.length}
              </span>
            </div>
          )}
        </div>

        {/* Center: title + spectrogram — takes all remaining space */}
        <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
          <p style={{ textAlign: 'center', fontSize: 13, color: '#d97706', marginBottom: 6, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.08em', fontFamily: 'monospace', wordBreak: 'break-all' }}>
            {title}
          </p>

          <div style={{ display: 'flex', alignItems: 'flex-start' }}>
            {/* Y-axis column */}
            <div style={{ display: 'flex', flexDirection: 'column', flexShrink: 0 }}>
              <YAxis freqBins={freqBins} height={spectrogramH} freqLo={freqLo} freqHi={hasFreqRange ? maxFreqHz : freqHi} />
              {mergedLanes && (
                <SongStructureLaneLabels laneOrder={laneOrder} visibility={lineVisibility} onToggle={toggleLineVisibility} />
              )}
              {/* Spacer matching XAxis + label height */}
              <div style={{ height: XAXIS_H + (showClock ? CLOCK_ROW_H : 0) + 20 }} />
            </div>

            {/* Scrollable canvas area + non-scrolling axis label */}
            <div style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
              <div ref={scrollRef} className="spectrogram-scroll" style={{ minWidth: 0, overflowY: 'hidden', position: 'relative' }}>
                <SpectrogramCanvas
                  magnitude={magnitude}
                  magnitudeIsUint8={magnitudeIsUint8}
                  freqBins={freqBins}
                  timeCols={timeCols}
                  structureLines={structureLines}
                  highlightedRange={highlightedRange}
                  repeatOverlays={repeatOverlays}
                  scrollRef={scrollRef}
                  brightness={brightness}
                  normMax={normMax}
                  onColClick={jobId && audioDurationSec ? handleColClick : undefined}
                  displayWidth={displayWidth}
                  containerHeight={spectrogramH}
                  displayHeight={canvasDisplayHeight}
                  jobId={jobId}
                  audioDurationSec={audioDurationSec}
                  audioRef={audioRef}
                />
                <div
                  ref={lineRef}
                  aria-hidden
                  style={{
                    position: 'absolute',
                    top: 0,
                    left: 0,
                    width: 3,
                    height: totalH,
                    borderLeft: '3px dashed #86efac',
                    pointerEvents: 'none',
                    zIndex: 10,
                    willChange: 'transform', // hint browser to promote to compositor layer
                  }}
                />
                {mergedLanes && audioDurationSec != null && audioDurationSec > 0 && (
                  <SongStructureLanes
                    laneOrder={laneOrder}
                    songs={laneSongs}
                    lanes={mergedLanes}
                    timeCols={timeCols}
                    audioDurationSec={audioDurationSec}
                    displayWidth={displayWidth}
                    scrollRef={scrollRef}
                    activeRange={structureHighlight}
                    onSelectRange={onLaneSelect}
                  />
                )}
              </div>
              <HorizontalScrollbar scrollRef={scrollRef} contentWidth={displayWidth} />
              <XAxis timeCols={timeCols} audioDurationSec={audioDurationSec} displayWidth={displayWidth} scrollRef={scrollRef} recordingStartMs={recordingStartMs} />
              <p style={{ textAlign: 'center', fontSize: 11, color: '#374151', margin: '4px 0 0', fontFamily: 'system-ui' }}>
                {showClock ? (
                  <>
                    Time from start{' · '}
                    <span style={{ color: '#1d4ed8' }}>Real time (UTC), recording starts {recordingStart}</span>
                  </>
                ) : 'Time (s)'}
              </p>
            </div>

            <ColorScaleBar height={spectrogramH} />
          </div>
        </div>

        {/* Right spacer — mirrors controls width to keep spectrogram truly centered */}
        <div style={{ width: spacerW, flexShrink: 0 }} aria-hidden />

      </div>
    </div>
  );
}
