import axios from "axios";

import type {
  JobAcceptedResponse,
  JobStatusResponse,
  NotesResponse,
} from "./types";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1",
});

export function getJobAudioUrl(jobId: string): string {
  return `${api.defaults.baseURL}/jobs/${jobId}/audio`;
}

export function getJobMidiUrl(jobId: string): string {
  return `${api.defaults.baseURL}/jobs/${jobId}/midi`;
}

export async function submitLink(url: string): Promise<JobAcceptedResponse> {
  const response = await api.post<JobAcceptedResponse>("/jobs/link", {
    url,
  });
  return response.data;
}

export async function submitUpload(file: File): Promise<JobAcceptedResponse> {
  const body = new FormData();
  body.append("file", file);

  const response = await api.post<JobAcceptedResponse>("/jobs/upload", body, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

export async function fetchJobStatus(jobId: string): Promise<JobStatusResponse> {
  const response = await api.get<JobStatusResponse>(`/jobs/${jobId}/status`);
  return response.data;
}

export async function fetchNotes(jobId: string): Promise<NotesResponse> {
  const response = await api.get<NotesResponse>(`/jobs/${jobId}/notes`);
  return response.data;
}

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") {
      return detail;
    }
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((item) => item.msg).filter(Boolean).join(", ");
    }
    return error.message;
  }

  return error instanceof Error ? error.message : "Something went wrong.";
}
