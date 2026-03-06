import axios from "axios";
import type {
  ExecutionResponse,
  Language,
  ProgramState,
  SliceResult,
} from "../types";

const BASE =
  import.meta.env.VITE_API_URL ?? "http://localhost:8000";

const client = axios.create({ baseURL: BASE });

export async function executeCode(
  code: string,
  language: Language,
): Promise<ExecutionResponse> {
  const { data } = await client.post<ExecutionResponse>("/api/execute", {
    code,
    language,
  });
  return data;
}

export async function replayAction(
  sessionId: string,
  action: "forward" | "backward" | "jump_step" | "jump_call" | "jump_depth",
  value?: number,
): Promise<ProgramState> {
  const { data } = await client.post<ProgramState>("/api/replay", {
    session_id: sessionId,
    action,
    value,
  });
  return data;
}

export async function computeSlice(
  sessionId: string,
  callId: number,
): Promise<SliceResult> {
  const { data } = await client.post<SliceResult>("/api/slice", {
    session_id: sessionId,
    call_id: callId,
  });
  return data;
}

export async function getTemplate(
  name: string,
  language: Language,
): Promise<{ code: string; language: string; name: string }> {
  const { data } = await client.get(`/api/templates/${name}/${language}`);
  return data;
}

export async function getTemplates(): Promise<
  Record<string, Record<string, string>>
> {
  const { data } = await client.get("/api/templates");
  return data;
}
