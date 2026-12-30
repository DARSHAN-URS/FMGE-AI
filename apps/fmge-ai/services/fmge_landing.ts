import { getApiBaseUrl } from "@/lib/api";

export interface ContactLeadPayload {
  name: string;
  email: string;
  phone?: string;
  target_exam_year?: string;
  medical_college?: string;
  country_of_study?: string;
  message: string;
}

export interface ContactLeadResponse {
  success: boolean;
  ticket_id: string;
  message: string;
}

/**
 * Submit a counseling or contact inquiry to the live FMGE AI backend endpoint.
 */
export async function submitContactLead(payload: ContactLeadPayload): Promise<ContactLeadResponse> {
  const res = await fetch(`${getApiBaseUrl()}/api/fmge/contact`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || `Failed to submit inquiry (HTTP ${res.status})`);
  }
  return data;
}
