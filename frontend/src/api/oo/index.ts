import { post } from "../../utils/request";

/** Request body for POST /api/v1/sessions/:id/oo/config */
export interface OOConfigRequest {
  file_path?: string;
  /** Session temporary upload; server resolves ResourceRef (preferred for user attachments). */
  attachment_id?: string;
  file_name: string;
  file_ext: string;
  mode?: string;
  user_id?: string;
  user_name?: string;
  lang?: string;
}

/** OnlyOffice JS API config (subset returned by backend) */
export interface OOConfigResponse {
  document: {
    title: string;
    url: string;
    fileType: string;
    key: string;
    permissions: {
      edit: boolean;
      comment: boolean;
      review: boolean;
      print: boolean;
      download: boolean;
      copy?: boolean;
      fillForms?: boolean;
      modifyFilter?: boolean;
      modifyContentControl?: boolean;
      chat?: boolean;
    };
  };
  documentType: string;
  editorConfig: {
    mode: string;
    lang: string;
    user: { id: string; name: string };
    callbackUrl: string;
    customization: {
      compactHeader?: boolean;
      compactToolbar?: boolean;
      toolbarNoTabs?: boolean;
      toolbar?: boolean;
      autosave?: boolean;
      forcesave?: boolean;
      spellcheck?: boolean;
    };
  };
  width?: string;
  height?: string;
  type?: string;
}

/**
 * Fetch the OnlyOffice editor configuration for opening a document.
 * POST /api/v1/sessions/:id/oo/config
 */
export async function fetchOOConfig(
  sessionId: string,
  req: OOConfigRequest,
): Promise<OOConfigResponse> {
  return post(`/api/v1/sessions/${sessionId}/oo/config`, req);
}