// Every call to the FastAPI backend goes through this file.
// The app holds no API keys: the server reads them from its own environment.

async function request(path, options = {}) {
  const response = await fetch(path, options);
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return body;
}

function postJson(path, data) {
  return request(path, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(data),
  });
}

export const getVoiceStatus = () => request("/voice/status");

export const extractStory = (story, names) => postJson("/cases/extract", { story, names });

export function transcribeRecording(blob, names) {
  const form = new FormData();
  form.append("file", blob, "recording.webm");
  names.forEach((name) => form.append("names", name));
  return request("/voice/transcribe", { method: "POST", body: form });
}

export const createCase = (caseBody) => postJson("/cases", caseBody);

export const getClock = (caseId) => request(`/cases/${caseId}/clock`);

export const getExplanation = (caseId, ruleId) =>
  request(`/cases/${caseId}/deadlines/${encodeURIComponent(ruleId)}/explain`);

export const draftRequest = (caseId, ruleId) =>
  postJson(`/cases/${caseId}/actions/draft`, ruleId ? { rule_id: ruleId } : {});

export const markSent = (caseId, sent) => postJson(`/cases/${caseId}/actions/sent`, sent);

export const listSent = (caseId) => request(`/cases/${caseId}/sent`);

export const textToSpeech = (text, targetLanguage) =>
  postJson("/voice/tts", { text, target_language: targetLanguage });
