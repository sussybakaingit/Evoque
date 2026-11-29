import { useCallback, useEffect, useRef, useState } from "react";

import { getJobAudioUrl } from "../api";

type AudioPlayer = {
  currentTime: number;
  noteTime: number;
  isPlaying: boolean;
  speed: number;
  offsetMs: number;
  play: () => Promise<void>;
  pause: () => void;
  stop: () => void;
  seek: (seconds: number) => void;
  setSpeed: (speed: number) => void;
  setOffsetMs: (offsetMs: number) => void;
};

export function useAudioPlayer(jobId: string, durationSeconds: number): AudioPlayer {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const isPlayingRef = useRef(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [speed, setSpeedState] = useState(1);
  const [offsetMs, setOffsetMsState] = useState(0);

  const offsetSec = offsetMs / 1000;
  const noteTime = currentTime - offsetSec;

  useEffect(() => {
    isPlayingRef.current = isPlaying;
  }, [isPlaying]);

  useEffect(() => {
    const audio = new Audio(getJobAudioUrl(jobId));
    audio.preload = "auto";
    audioRef.current = audio;

    const syncTime = () => {
      setCurrentTime(audio.currentTime);
    };

    const handleEnded = () => {
      setIsPlaying(false);
    };

    audio.addEventListener("timeupdate", syncTime);
    audio.addEventListener("seeked", syncTime);
    audio.addEventListener("ended", handleEnded);

    return () => {
      audio.pause();
      audio.removeEventListener("timeupdate", syncTime);
      audio.removeEventListener("seeked", syncTime);
      audio.removeEventListener("ended", handleEnded);
      audioRef.current = null;
    };
  }, [jobId]);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) {
      return;
    }
    audio.playbackRate = speed;
  }, [speed]);

  useEffect(() => {
    let frameId = 0;

    const tick = () => {
      const audio = audioRef.current;
      if (audio && isPlayingRef.current) {
        setCurrentTime(audio.currentTime);
      }
      frameId = window.requestAnimationFrame(tick);
    };

    frameId = window.requestAnimationFrame(tick);
    return () => window.cancelAnimationFrame(frameId);
  }, []);

  const play = useCallback(async () => {
    const audio = audioRef.current;
    if (!audio) {
      return;
    }

    if (durationSeconds > 0 && audio.currentTime >= durationSeconds) {
      audio.currentTime = 0;
      setCurrentTime(0);
    }

    try {
      await audio.play();
      setIsPlaying(true);
    } catch {
      setIsPlaying(false);
    }
  }, [durationSeconds]);

  const pause = useCallback(() => {
    audioRef.current?.pause();
    setIsPlaying(false);
  }, []);

  const stop = useCallback(() => {
    const audio = audioRef.current;
    if (!audio) {
      return;
    }

    audio.pause();
    audio.currentTime = 0;
    setCurrentTime(0);
    setIsPlaying(false);
  }, []);

  const seek = useCallback(
    (seconds: number) => {
      const audio = audioRef.current;
      if (!audio) {
        return;
      }

      const clamped = Math.max(0, Math.min(durationSeconds || audio.duration || 0, seconds));
      audio.currentTime = clamped;
      setCurrentTime(clamped);
    },
    [durationSeconds],
  );

  const setSpeed = useCallback((nextSpeed: number) => {
    setSpeedState(Math.max(0.5, Math.min(2, nextSpeed)));
  }, []);

  const setOffsetMs = useCallback((nextOffsetMs: number) => {
    setOffsetMsState(Math.max(-500, Math.min(500, nextOffsetMs)));
  }, []);

  return {
    currentTime,
    noteTime,
    isPlaying,
    speed,
    offsetMs,
    play,
    pause,
    stop,
    seek,
    setSpeed,
    setOffsetMs,
  };
}
