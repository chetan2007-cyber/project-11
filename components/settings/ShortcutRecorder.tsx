'use client';

import React, { useEffect, useState } from 'react';
import { AlertTriangle, Keyboard } from 'lucide-react';
import { DEFAULT_SHORTCUT, ShortcutConfig } from '@/lib/mock-data';
import { Button } from '@/components/ui/Button';
import { KeycapGroup } from '@/components/ui/Keycap';

const FORBIDDEN_SOLO_CODES = new Set([
  'Escape',
  'Tab',
  'Enter',
  'Backspace',
  'Space',
]);

const RESERVED_COMBOS = new Set([
  'Ctrl+W',
  'Ctrl+T',
  'Ctrl+N',
  'Ctrl+R',
  'Ctrl+L',
  'Ctrl+Tab',
  'F5',
]);

function formatCodeLabel(code: string): string {
  if (code === 'Space') return 'Space';
  if (code === 'AltRight') return 'Right Alt';
  if (code === 'AltLeft') return 'Left Alt';
  if (code === 'ControlRight') return 'Right Ctrl';
  if (code === 'ControlLeft') return 'Left Ctrl';
  if (code === 'ShiftRight') return 'Right Shift';
  if (code === 'ShiftLeft') return 'Left Shift';
  if (code === 'MetaRight') return 'Right Meta';
  if (code === 'MetaLeft') return 'Left Meta';
  if (code.startsWith('Key')) return code.slice(3);
  if (code.startsWith('Digit')) return code.slice(5);
  return code;
}

function isModifierCode(code: string): boolean {
  return (
    code === 'ControlLeft' ||
    code === 'ControlRight' ||
    code === 'AltLeft' ||
    code === 'AltRight' ||
    code === 'ShiftLeft' ||
    code === 'ShiftRight' ||
    code === 'MetaLeft' ||
    code === 'MetaRight'
  );
}

function buildKeysArray(
  code: string,
  ctrl: boolean,
  alt: boolean,
  shift: boolean,
  meta: boolean
): string[] {
  if (isModifierCode(code)) {
    return [formatCodeLabel(code)];
  }
  const keys: string[] = [];
  if (ctrl) keys.push('Ctrl');
  if (alt) keys.push('Alt');
  if (shift) keys.push('Shift');
  if (meta) keys.push('Meta');
  keys.push(formatCodeLabel(code));
  return keys;
}

export function ShortcutRecorder({
  value,
  onChange,
}: {
  value: ShortcutConfig;
  onChange: (next: ShortcutConfig) => void;
}) {
  const [recording, setRecording] = useState(false);
  const [previewKeys, setPreviewKeys] = useState<string[] | null>(null);
  const [pendingCandidate, setPendingCandidate] = useState<ShortcutConfig | null>(
    null
  );
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [warnMsg, setWarnMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!recording) return;

    const onKeyDown = (e: KeyboardEvent) => {
      e.preventDefault();
      e.stopPropagation();

      if (e.code === 'Escape') {
        setRecording(false);
        setPreviewKeys(null);
        setPendingCandidate(null);
        setErrorMsg(null);
        return;
      }

      const hasModifier = e.ctrlKey || e.altKey || e.shiftKey || e.metaKey;
      const isMod = isModifierCode(e.code);
      const isFunctionKey = /^F([1-9]|1[0-2])$/.test(e.code);
      const isPlainAlphaNum =
        e.code.startsWith('Key') || e.code.startsWith('Digit');

      const keys = buildKeysArray(
        e.code,
        e.ctrlKey,
        e.altKey,
        e.shiftKey,
        e.metaKey
      );
      setPreviewKeys(keys);

      // Allow single Right Alt (or any right/left modifier alone if released without other key),
      // function keys, or any key with a modifier.
      if (!hasModifier && !isMod && (FORBIDDEN_SOLO_CODES.has(e.code) || isPlainAlphaNum || !isFunctionKey)) {
        setErrorMsg(
          'Pick a function key, Space with a modifier, or a combination like Ctrl + Shift + K.'
        );
        setPendingCandidate(null);
        return;
      }

      setErrorMsg(null);
      const label = keys.join(' + ');
      const comboKey = keys.join('+');
      setWarnMsg(
        RESERVED_COMBOS.has(comboKey)
          ? 'This may be intercepted by your browser.'
          : null
      );

      setPendingCandidate({
        ...value,
        code: e.code,
        ctrl: isMod ? false : e.ctrlKey,
        alt: isMod ? false : e.altKey,
        shift: isMod ? false : e.shiftKey,
        meta: isMod ? false : e.metaKey,
        keys,
        label,
      });
    };

    const onKeyUp = (e: KeyboardEvent) => {
      e.preventDefault();
      e.stopPropagation();
      if (pendingCandidate) {
        onChange(pendingCandidate);
        setRecording(false);
        setPreviewKeys(null);
        setPendingCandidate(null);
      }
    };

    window.addEventListener('keydown', onKeyDown, true);
    window.addEventListener('keyup', onKeyUp, true);
    return () => {
      window.removeEventListener('keydown', onKeyDown, true);
      window.removeEventListener('keyup', onKeyUp, true);
    };
  }, [recording, pendingCandidate, onChange, value]);

  return (
    <div className="space-y-5">
      <div>
        <div className="flex items-center gap-2">
          <Keyboard className="w-5 h-5 text-[#0F172A]" />
          <h3 className="text-[17px] font-semibold text-[#0F172A]">
            Voice Activation Shortcut
          </h3>
        </div>
        <p className="text-[14px] text-[#64748B] mt-1">
          Press your shortcut anywhere in HuddlePilot to start talking, just like Wispr Flow.
        </p>
      </div>

      {/* Current shortcut + Change button */}
      <div className="flex flex-wrap items-center gap-3">
        <div
          className={`min-w-[260px] px-4 py-2.5 rounded-lg border flex items-center justify-between gap-3 ${
            recording
              ? 'border-2 border-[#0B65C2] bg-[#EFF6FF] animate-pulse'
              : 'border-[#E2E8F0] bg-[#F8FAFC]'
          }`}
        >
          {recording ? (
            previewKeys ? (
              <KeycapGroup keys={previewKeys} />
            ) : (
              <span className="text-[13px] font-medium text-[#0B65C2]">
                Press any key or key combination… (Esc to cancel)
              </span>
            )
          ) : (
            <KeycapGroup keys={value.keys} />
          )}
        </div>

        <Button
          type="button"
          variant="outline"
          onClick={() => {
            setErrorMsg(null);
            setPreviewKeys(null);
            setPendingCandidate(null);
            setRecording((r) => !r);
          }}
        >
          {recording ? 'Cancel' : 'Change shortcut'}
        </Button>

        <button
          type="button"
          onClick={() => {
            setErrorMsg(null);
            setWarnMsg(null);
            onChange({
              ...value,
              code: DEFAULT_SHORTCUT.code,
              ctrl: DEFAULT_SHORTCUT.ctrl,
              alt: DEFAULT_SHORTCUT.alt,
              shift: DEFAULT_SHORTCUT.shift,
              meta: DEFAULT_SHORTCUT.meta,
              keys: DEFAULT_SHORTCUT.keys,
              label: DEFAULT_SHORTCUT.label,
            });
          }}
          className="text-[13px] font-medium text-[#0B65C2] hover:underline cursor-pointer px-2 py-1"
        >
          Reset to default
        </button>
      </div>

      {errorMsg && (
        <p className="text-[13px] font-medium text-[#C81E1E]">{errorMsg}</p>
      )}
      {warnMsg && !errorMsg && (
        <p className="text-[13px] font-medium text-[#B45309] flex items-center gap-1.5">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{warnMsg}</span>
        </p>
      )}

      {/* Activation mode radio cards */}
      <div className="space-y-2">
        <span className="block text-[14px] font-medium text-[#0F172A]">
          Activation Mode
        </span>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <button
            type="button"
            onClick={() => onChange({ ...value, mode: 'hold' })}
            className={`text-left p-4 rounded-xl transition-colors cursor-pointer ${
              value.mode === 'hold'
                ? 'border-2 border-[#0B65C2] bg-[#EFF6FF]'
                : 'border border-[#E2E8F0] bg-white hover:bg-slate-50'
            }`}
          >
            <div className="flex items-center gap-2">
              <span
                className={`w-4 h-4 rounded-full border flex items-center justify-center ${
                  value.mode === 'hold'
                    ? 'border-[#0B65C2]'
                    : 'border-[#CBD5E1]'
                }`}
              >
                {value.mode === 'hold' && (
                  <span className="w-2 h-2 rounded-full bg-[#0B65C2]" />
                )}
              </span>
              <span className="text-[15px] font-semibold text-[#0F172A]">
                Hold to talk
              </span>
            </div>
            <p className="text-[13px] text-[#64748B] mt-1 pl-6">
              Listening starts on keydown and stops on keyup (Wispr Flow default).
            </p>
          </button>

          <button
            type="button"
            onClick={() => onChange({ ...value, mode: 'toggle' })}
            className={`text-left p-4 rounded-xl transition-colors cursor-pointer ${
              value.mode === 'toggle'
                ? 'border-2 border-[#0B65C2] bg-[#EFF6FF]'
                : 'border border-[#E2E8F0] bg-white hover:bg-slate-50'
            }`}
          >
            <div className="flex items-center gap-2">
              <span
                className={`w-4 h-4 rounded-full border flex items-center justify-center ${
                  value.mode === 'toggle'
                    ? 'border-[#0B65C2]'
                    : 'border-[#CBD5E1]'
                }`}
              >
                {value.mode === 'toggle' && (
                  <span className="w-2 h-2 rounded-full bg-[#0B65C2]" />
                )}
              </span>
              <span className="text-[15px] font-semibold text-[#0F172A]">
                Press to toggle
              </span>
            </div>
            <p className="text-[13px] text-[#64748B] mt-1 pl-6">
              Press once to start listening, press again to stop and send.
            </p>
          </button>
        </div>
      </div>

      {/* Checkboxes */}
      <div className="space-y-2.5">
        <label className="flex items-center gap-2.5 text-[14px] text-[#0F172A] cursor-pointer">
          <input
            type="checkbox"
            checked={value.soundCue}
            onChange={(e) => onChange({ ...value, soundCue: e.target.checked })}
            className="w-4 h-4 accent-[#0B65C2] rounded cursor-pointer"
          />
          <span>Play a sound cue when listening starts and stops</span>
        </label>

        <label className="flex items-center gap-2.5 text-[14px] text-[#0F172A] cursor-pointer">
          <input
            type="checkbox"
            checked={value.showFloatingRecorder}
            onChange={(e) =>
              onChange({ ...value, showFloatingRecorder: e.target.checked })
            }
            className="w-4 h-4 accent-[#0B65C2] rounded cursor-pointer"
          />
          <span>Show floating recorder while listening</span>
        </label>

        <label className="flex items-center gap-2.5 text-[14px] text-[#0F172A] cursor-pointer">
          <input
            type="checkbox"
            checked={value.autoSend}
            onChange={(e) => onChange({ ...value, autoSend: e.target.checked })}
            className="w-4 h-4 accent-[#0B65C2] rounded cursor-pointer"
          />
          <span>Send automatically when I stop talking</span>
        </label>
      </div>

      <p className="text-[12px] text-[#64748B]">
        Works while HuddlePilot is open in this tab. Esc cancels a recording.
      </p>
    </div>
  );
}
