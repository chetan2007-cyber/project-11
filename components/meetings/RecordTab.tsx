'use client';

import React, { useEffect, useRef, useState } from 'react';
import {
  CheckCircle2,
  Loader2,
  Mic,
  Monitor,
  ShieldCheck,
  Sparkles,
  Square,
  Upload,
} from 'lucide-react';
import { useHuddleStore } from '@/lib/store';
import { processMeetingAudio } from '@/lib/mock-api';
import {
  createMeeting,
  getMeetingSummary,
  getMeetingTranscript,
  listReviewTasks,
  recordConsent,
  uploadMeetingAudio,
} from '@/lib/api/meetings';
import { mapBackendMeeting } from '@/lib/api/mappers';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Waveform } from './Waveform';

const SAMPLE_OPTIONS = [
  'Backend & UI Sprint Alignment (English)',
  'Sprint Kickoff & API Alignment',
  'Kannada-English Standup (Mixed)',
  'Hindi HR Sync (Mixed)',
];

const PIPELINE_STEPS = [
  'Transcribing',
  'Identifying speakers',
  'Extracting tasks',
];

export function RecordTab({
  onMeetingCreated,
}: {
  onMeetingCreated: (meetingId: string) => void;
}) {
  const addMeeting = useHuddleStore((s) => s.addMeeting);
  const addToast = useHuddleStore((s) => s.addToast);
  const isAuthenticated = useHuddleStore((s) => s.isAuthenticated);
  const activeTeamId = useHuddleStore((s) => s.activeTeamId);
  const hydrateFromBackend = useHuddleStore((s) => s.hydrateFromBackend);

  const [mode, setMode] = useState<'offline' | 'online'>('offline');
  const [title, setTitle] = useState('New Meeting');
  const [language, setLanguage] = useState('Auto / Mixed Multilingual');
  const [consent, setConsent] = useState(true);
  const [consentError, setConsentError] = useState(false);

  const [recording, setRecording] = useState(false);
  const [seconds, setSeconds] = useState(0);
  const [pipelineStep, setPipelineStep] = useState<number | null>(null);
  const [sampleName, setSampleName] = useState(SAMPLE_OPTIONS[0]);

  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!recording) return;
    const id = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, [recording]);

  const runPipeline = async (opts: { title: string; sampleName?: string; file?: Blob; filename?: string }) => {
    setPipelineStep(0);

    if (isAuthenticated && activeTeamId) {
      try {
        const langCode = language.includes('Kannada') ? 'kn-en' : 'en';
        const createdMtg = await createMeeting({
          team_id: activeTeamId,
          title: opts.title,
          meeting_type: mode === 'online' ? 'ONLINE' : 'OFFLINE',
          source: 'MANUAL_UPLOAD',
          language: langCode,
        });
        await recordConsent(createdMtg.id, 'GRANTED');
        setPipelineStep(1);

        const audioBlob =
          opts.file ||
          new Blob([new Uint8Array([82, 73, 70, 70, 36, 0, 0, 0, 87, 65, 86, 69])], { type: 'audio/wav' });
        await uploadMeetingAudio(createdMtg.id, audioBlob, opts.filename || 'recording.wav', true);
        setPipelineStep(2);

        const [trRes, sumRes, revTasks] = await Promise.all([
          getMeetingTranscript(createdMtg.id),
          getMeetingSummary(createdMtg.id),
          listReviewTasks(createdMtg.id),
        ]);
        const mapped = mapBackendMeeting(
          { ...createdMtg, summary: sumRes.summary, processing_status: 'REVIEW_REQUIRED' },
          trRes.segments,
          revTasks
        );
        addMeeting(mapped);
        await hydrateFromBackend();
        setPipelineStep(null);
        setSeconds(0);
        addToast({
          title: 'Meeting processed on backend',
          description: `${revTasks.length} action items extracted for review.`,
          variant: 'success',
        });
        onMeetingCreated(createdMtg.id);
        return;
      } catch (err) {
        setPipelineStep(null);
        addToast({
          title: 'Meeting processing failed',
          description: err instanceof Error ? err.message : 'Backend error',
          variant: 'error',
        });
        return;
      }
    }

    await new Promise((r) => setTimeout(r, 500));
    setPipelineStep(1);
    await new Promise((r) => setTimeout(r, 500));
    setPipelineStep(2);

    const createdData = await processMeetingAudio({
      title: opts.title,
      language,
      sampleName: opts.sampleName,
    });

    const created = addMeeting(createdData);
    setPipelineStep(null);
    setSeconds(0);
    addToast({
      title: 'Meeting processed',
      description: `${created.tasksExtractedCount} action items extracted for review.`,
      variant: 'success',
    });
    onMeetingCreated(created.id);
  };

  const handleStartRecording = () => {
    if (!consent) {
      setConsentError(true);
      addToast({
        title: 'Please confirm participant consent first.',
        variant: 'warning',
      });
      return;
    }
    setConsentError(false);
    setSeconds(0);
    setRecording(true);
  };

  const handleStopRecording = async () => {
    setRecording(false);
    await runPipeline({ title: title.trim() || 'New Meeting' });
  };

  const handleUploadClick = () => {
    if (!consent) {
      setConsentError(true);
      addToast({
        title: 'Please confirm participant consent first.',
        variant: 'warning',
      });
      return;
    }
    setConsentError(false);
    fileInputRef.current?.click();
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    e.target.value = '';
    const cleanTitle = file.name.replace(/\.[^/.]+$/, '');
    await runPipeline({ title: title === 'New Meeting' ? cleanTitle : title, file, filename: file.name });
  };

  const mm = String(Math.floor(seconds / 60)).padStart(2, '0');
  const ss = String(seconds % 60).padStart(2, '0');

  return (
    <Card className="p-6 md:p-7 space-y-6">
      {/* Card Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-[18px] font-medium text-[#0F172A]">
            Capture a meeting
          </h2>
          <p className="text-[14px] text-[#64748B] mt-0.5">
            Record or upload audio. HuddlePilot transcribes it, identifies speakers, and extracts tasks.
          </p>
        </div>

        <div className="flex items-center gap-3 shrink-0">
          <span
            className={`inline-flex items-center gap-2 px-3 py-1 rounded-full text-[13px] font-medium border ${
              recording
                ? 'bg-red-50 border-red-200 text-[#C81E1E]'
                : 'bg-slate-50 border-[#E2E8F0] text-[#475569]'
            }`}
          >
            <span
              className={`w-2 h-2 rounded-full ${
                recording ? 'bg-[#EF4444] animate-pulse' : 'bg-[#94A3B8]'
              }`}
            />
            {recording ? 'Recording' : 'Ready'}
          </span>

          <span className="font-mono font-bold text-[18px] text-[#0F172A] tabular-nums">
            {mm}:{ss}
          </span>
        </div>
      </div>

      {/* Recording Mode */}
      <div className="space-y-2.5">
        <label className="block text-[14px] font-medium text-[#0F172A]">
          Meeting Recording Mode
        </label>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <button
            type="button"
            onClick={() => setMode('offline')}
            className={`text-left p-4 rounded-xl transition-colors cursor-pointer flex items-start gap-3.5 ${
              mode === 'offline'
                ? 'border-2 border-[#0B65C2] bg-[#EFF6FF]'
                : 'border border-[#E2E8F0] bg-white hover:bg-slate-50'
            }`}
          >
            <div
              className={`w-10 h-10 rounded-lg flex items-center justify-center shrink-0 ${
                mode === 'offline'
                  ? 'bg-[#0B65C2] text-white'
                  : 'bg-[#F1F5F9] text-[#475569]'
              }`}
            >
              <Mic className="w-5 h-5" />
            </div>
            <div>
              <div className="text-[15px] font-semibold text-[#0F172A]">
                Offline Meeting – Microphone
              </div>
              <div className="text-[13px] text-[#64748B] mt-0.5 leading-snug">
                In-person or room conversation captured via laptop microphone.
              </div>
            </div>
          </button>

          <button
            type="button"
            onClick={() => setMode('online')}
            className={`text-left p-4 rounded-xl transition-colors cursor-pointer flex items-start gap-3.5 ${
              mode === 'online'
                ? 'border-2 border-[#0B65C2] bg-[#EFF6FF]'
                : 'border border-[#E2E8F0] bg-white hover:bg-slate-50'
            }`}
          >
            <div
              className={`w-10 h-10 rounded-lg flex items-center justify-center shrink-0 ${
                mode === 'online'
                  ? 'bg-[#0B65C2] text-white'
                  : 'bg-[#F1F5F9] text-[#475569]'
              }`}
            >
              <Monitor className="w-5 h-5" />
            </div>
            <div>
              <div className="text-[15px] font-semibold text-[#0F172A]">
                Online Meeting – Browser Tab Audio
              </div>
              <div className="text-[13px] text-[#64748B] mt-0.5 leading-snug">
                Google Meet, Microsoft Teams, or Zoom browser tab audio capture.
              </div>
            </div>
          </button>
        </div>
      </div>

      {/* Title & Language */}
      <div className="grid grid-cols-1 md:grid-cols-[1fr_280px] gap-4">
        <div className="space-y-1.5">
          <label
            htmlFor="meeting-title-input"
            className="block text-[14px] font-medium text-[#0F172A]"
          >
            Meeting Title
          </label>
          <input
            id="meeting-title-input"
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] text-[15px] text-[#0F172A] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
          />
        </div>

        <div className="space-y-1.5">
          <label
            htmlFor="meeting-lang-select"
            className="block text-[14px] font-medium text-[#0F172A]"
          >
            Meeting Language
          </label>
          <select
            id="meeting-lang-select"
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="w-full h-10 px-3.5 rounded-lg border border-[#E2E8F0] bg-white text-[15px] text-[#0F172A] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
          >
            <option>Auto / Mixed Multilingual</option>
            <option>English</option>
            <option>Kannada</option>
            <option>Hindi</option>
            <option>Tamil</option>
            <option>Telugu</option>
          </select>
        </div>
      </div>

      {/* Consent Box */}
      <div
        className={`rounded-lg border p-4 flex items-start gap-3 ${
          consentError
            ? 'bg-red-50/70 border-red-300'
            : 'bg-[#F8FAFC] border-[#E2E8F0]'
        }`}
      >
        <input
          id="consent-checkbox"
          type="checkbox"
          checked={consent}
          onChange={(e) => {
            setConsent(e.target.checked);
            if (e.target.checked) setConsentError(false);
          }}
          className="mt-1 w-4 h-4 accent-[#0B65C2] rounded cursor-pointer"
        />
        <label htmlFor="consent-checkbox" className="cursor-pointer flex-1">
          <div className="flex items-center gap-1.5 text-[14px] font-semibold text-[#0F172A]">
            <ShieldCheck className="w-4 h-4 text-[#0B65C2]" />
            <span>Participant Consent Confirmed</span>
          </div>
          <p className="text-[13px] text-[#64748B] mt-0.5">
            All meeting participants have been informed and agreed to audio recording and AI task extraction.
          </p>
          {consentError && (
            <p className="text-[13px] text-[#C81E1E] font-medium mt-1">
              Please confirm participant consent first.
            </p>
          )}
        </label>
      </div>

      {/* Live Waveform while recording */}
      {recording && <Waveform active={recording} />}

      {/* 3-step pipeline progress */}
      {pipelineStep !== null && (
        <div className="bg-[#EFF6FF] border border-[#BFDBFE] rounded-lg p-4 flex flex-wrap items-center gap-6">
          {PIPELINE_STEPS.map((stepLabel, idx) => {
            const done = idx < pipelineStep;
            const current = idx === pipelineStep;
            return (
              <div key={stepLabel} className="flex items-center gap-2 text-[14px]">
                {done ? (
                  <CheckCircle2 className="w-4 h-4 text-[#047857]" />
                ) : current ? (
                  <Loader2 className="w-4 h-4 text-[#0B65C2] animate-spin" />
                ) : (
                  <span className="w-4 h-4 rounded-full border border-[#CBD5E1]" />
                )}
                <span
                  className={
                    current
                      ? 'font-semibold text-[#0B65C2]'
                      : done
                      ? 'font-medium text-[#047857]'
                      : 'text-[#64748B]'
                  }
                >
                  {stepLabel}
                </span>
              </div>
            );
          })}
        </div>
      )}

      {/* Action Buttons */}
      <div className="flex flex-wrap items-center gap-3">
        {!recording ? (
          <Button
            variant="primary"
            onClick={handleStartRecording}
            disabled={pipelineStep !== null}
          >
            <Mic className="w-4 h-4" />
            <span>Start Recording</span>
          </Button>
        ) : (
          <Button variant="danger" onClick={handleStopRecording}>
            <Square className="w-4 h-4 fill-current" />
            <span>Stop Recording</span>
          </Button>
        )}

        <Button
          variant="outline"
          onClick={handleUploadClick}
          disabled={recording || pipelineStep !== null}
        >
          <Upload className="w-4 h-4" />
          <span>Upload Audio</span>
        </Button>
        <input
          ref={fileInputRef}
          type="file"
          accept="audio/*"
          className="hidden"
          onChange={handleFileChange}
        />
      </div>

      {/* Divider + Demo Sample Mode */}
      <div className="border-t border-[#E2E8F0] pt-5 flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2 text-[14px]">
          <Sparkles className="w-4 h-4 text-[#EA580C] shrink-0" />
          <span className="font-semibold text-[#0F172A]">Demo Sample Mode</span>
          <span className="text-[#64748B]">(no mic or paid API key required):</span>
        </div>

        <select
          aria-label="Demo Sample Meeting"
          value={sampleName}
          onChange={(e) => setSampleName(e.target.value)}
          disabled={recording || pipelineStep !== null}
          className="h-9 px-3 rounded-lg border border-[#E2E8F0] bg-white text-[14px] text-[#0F172A] focus:outline-none focus:ring-2 focus:ring-[#0B65C2]"
        >
          {SAMPLE_OPTIONS.map((opt) => (
            <option key={opt} value={opt}>
              {opt}
            </option>
          ))}
        </select>

        <Button
          variant="outline"
          size="sm"
          className="border-[#0B65C2] text-[#0B65C2] hover:bg-[#EFF6FF] h-9 px-3.5"
          disabled={recording || pipelineStep !== null}
          onClick={() => runPipeline({ title: sampleName, sampleName })}
        >
          Run Sample Meeting
        </Button>
      </div>
    </Card>
  );
}
