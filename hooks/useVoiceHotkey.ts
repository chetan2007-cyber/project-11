'use client';

import { useEffect, useRef } from 'react';
import { ShortcutConfig } from '@/lib/mock-data';

function isEditableElement(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  const tag = target.tagName.toLowerCase();
  return (
    tag === 'input' ||
    tag === 'textarea' ||
    tag === 'select' ||
    target.isContentEditable
  );
}

function matchesShortcut(e: KeyboardEvent, s: ShortcutConfig): boolean {
  if (e.code !== s.code) return false;
  // For single modifier keys (like AltRight alone), allow the modifier itself
  const isModifierKeyItself =
    s.code === 'AltRight' ||
    s.code === 'AltLeft' ||
    s.code === 'ControlRight' ||
    s.code === 'ControlLeft' ||
    s.code === 'ShiftRight' ||
    s.code === 'ShiftLeft' ||
    s.code === 'MetaRight' ||
    s.code === 'MetaLeft';

  if (isModifierKeyItself) {
    return true;
  }

  return (
    e.ctrlKey === s.ctrl &&
    e.altKey === s.alt &&
    e.shiftKey === s.shift &&
    e.metaKey === s.meta
  );
}

export function useVoiceHotkey({
  shortcut,
  isListening,
  isOpen,
  disabled,
  onStart,
  onStop,
  onCancel,
}: {
  shortcut: ShortcutConfig;
  isListening: boolean;
  isOpen: boolean;
  disabled?: boolean;
  onStart: () => void;
  onStop: () => void;
  onCancel: () => void;
}) {
  const holdActiveRef = useRef(false);

  useEffect(() => {
    if (disabled) return;

    const hasModifier =
      shortcut.ctrl || shortcut.alt || shortcut.shift || shortcut.meta;

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.repeat) return;

      if (e.code === 'Escape' && isOpen) {
        e.preventDefault();
        holdActiveRef.current = false;
        onCancel();
        return;
      }

      if (!matchesShortcut(e, shortcut)) return;

      // If shortcut has no modifier (e.g. F9 or Right Alt), ignore inside inputs
      if (!hasModifier && isEditableElement(e.target)) {
        return;
      }

      e.preventDefault();

      if (shortcut.mode === 'hold') {
        if (!isListening) {
          holdActiveRef.current = true;
          onStart();
        }
      } else {
        if (isListening) {
          onStop();
        } else {
          onStart();
        }
      }
    };

    const onKeyUp = (e: KeyboardEvent) => {
      if (shortcut.mode !== 'hold') return;
      if (!holdActiveRef.current) return;

      // Stop if the primary key or any required modifier is released
      const releasedPrimary = e.code === shortcut.code;
      const releasedCtrl = shortcut.ctrl && !e.ctrlKey;
      const releasedAlt = shortcut.alt && !e.altKey;
      const releasedShift = shortcut.shift && !e.shiftKey;
      const releasedMeta = shortcut.meta && !e.metaKey;

      if (
        releasedPrimary ||
        releasedCtrl ||
        releasedAlt ||
        releasedShift ||
        releasedMeta
      ) {
        holdActiveRef.current = false;
        onStop();
      }
    };

    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
    };
  }, [shortcut, isListening, isOpen, disabled, onStart, onStop, onCancel]);
}
