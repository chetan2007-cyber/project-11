'use client';

import { useEffect, useRef, useState } from 'react';

export function useMicLevel(active: boolean, barCount = 7) {
  const [levels, setLevels] = useState<number[]>(() => Array(barCount).fill(0.3));
  const [hasRealMic, setHasRealMic] = useState(false);
  const [permissionDenied, setPermissionDenied] = useState(false);

  const streamRef = useRef<MediaStream | null>(null);
  const ctxRef = useRef<AudioContext | null>(null);
  const rafRef = useRef<number | null>(null);

  useEffect(() => {
    if (!active) {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
      }
      if (ctxRef.current) {
        ctxRef.current.close().catch(() => {});
        ctxRef.current = null;
      }
      setHasRealMic(false);
      return;
    }

    let cancelled = false;

    async function initMic() {
      if (typeof navigator === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        setPermissionDenied(false);
        streamRef.current = stream;
        const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
        const ctx = new AudioCtx();
        ctxRef.current = ctx;
        const source = ctx.createMediaStreamSource(stream);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 64;
        source.connect(analyser);
        const data = new Uint8Array(analyser.frequencyBinCount);
        setHasRealMic(true);

        const tick = () => {
          if (cancelled) return;
          analyser.getByteFrequencyData(data);
          const next: number[] = [];
          const step = Math.max(1, Math.floor(data.length / barCount));
          for (let i = 0; i < barCount; i++) {
            const val = data[Math.min(data.length - 1, i * step)] / 255;
            next.push(Math.max(0.22, Math.min(1, val * 1.45)));
          }
          setLevels(next);
          rafRef.current = requestAnimationFrame(tick);
        };
        tick();
      } catch (err) {
        if (!cancelled) {
          const name = (err as Error)?.name || '';
          if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
            setPermissionDenied(true);
          }
          setHasRealMic(false);
        }
      }
    }

    initMic();

    return () => {
      cancelled = true;
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((t) => t.stop());
        streamRef.current = null;
      }
      if (ctxRef.current) {
        ctxRef.current.close().catch(() => {});
        ctxRef.current = null;
      }
    };
  }, [active, barCount]);

  return { levels, hasRealMic, permissionDenied };
}
