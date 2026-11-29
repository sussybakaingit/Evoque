export type JobStatus =
  | "queued"
  | "downloading"
  | "extracting"
  | "transcribing"
  | "postprocessing"
  | "done"
  | "failed";

export type JobAcceptedResponse = {
  job_id: string;
  status: JobStatus;
  created_at: string;
};

export type JobStatusResponse = {
  job_id: string;
  status: JobStatus;
  progress: number;
  stage_message: string;
  created_at: string;
  completed_at: string | null;
  error: string | null;
};

export type NoteEvent = {
  pitch: number;
  pitch_name: string;
  start_time: number;
  duration: number;
  velocity: number;
  confidence: number;
};

export type NotesResponse = {
  job_id: string;
  tempo_bpm: number;
  duration_seconds: number;
  note_count: number;
  notes: NoteEvent[];
};
