// Same origin by default: nginx (and the Vite dev server) forward /api to the backend.
const API_BASE = import.meta.env.VITE_API_URL || "";

export interface PersonBrief {
  id: number;
  first_name: string;
  last_name: string;
  title_prefix: string | null;
  title_suffix: string | null;
}

export interface KuvEntryBrief {
  id: number;
  kuv_type: "management_substitute" | "real_owner" | "unknown";
  confidence_score: number | null;
  source_document_id: number | null;
  person: PersonBrief | null;
}

export interface CompanyListItem {
  id: number;
  ico: string;
  name: string;
  legal_form: string | null;
  registration_date: string | null;
  deletion_date: string | null;
  cislo_vlozky: string;
  kuv_entries: KuvEntryBrief[];
  red_flag_count: number;
}

export interface PaginatedCompanies {
  items: CompanyListItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface DocumentDetail {
  id: number;
  rpvs_doc_id: number;
  cislo_vlozky: string;
  valid_from: string | null;
  valid_to: string | null;
  parsed_at: string | null;
  kuv_type_detected: string | null;
  detected_patterns: Record<string, unknown> | null;
}

export interface RedFlagBrief {
  id: number;
  flag_type: "section_6a_exemption" | "kuv_many_companies" | "frequent_kuv_changes";
  severity: "high" | "medium" | "low";
  details: Record<string, unknown>;
}

export interface CompanyDetail {
  id: number;
  ico: string;
  name: string;
  legal_form: string | null;
  address_street: string | null;
  address_city: string | null;
  address_zip: string | null;
  registration_date: string | null;
  deletion_date: string | null;
  cislo_vlozky: string;
  rpvs_partner_id: number;
  kuv_entries: KuvEntryBrief[];
  documents: DocumentDetail[];
  red_flags: RedFlagBrief[];
}

export interface RedFlagListItem {
  id: number;
  flag_type: string;
  severity: string;
  details: Record<string, unknown>;
  company_id: number;
  company_name: string;
  person_id: number | null;
  person_name: string | null;
}

export interface PaginatedRedFlags {
  items: RedFlagListItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface GraphNode {
  data: {
    id: string;
    label: string;
    type: string;
    kuv_type?: string | null;
  };
}

export interface GraphEdge {
  data: {
    source: string;
    target: string;
    relationship: string;
  };
}

export interface GraphResponse {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface StatsResponse {
  total_companies: number;
  management_substitute_count: number;
  real_owner_count: number;
  unknown_count: number;
  total_red_flags: number;
  red_flags_by_type: Record<string, number>;
}

export async function fetchCompanies(params: {
  page?: number;
  page_size?: number;
  search?: string;
  kuv_type?: string;
  has_red_flag?: boolean;
  sort_order?: string;
}): Promise<PaginatedCompanies> {
  const url = new URL(`${API_BASE}/api/v1/companies`, window.location.origin);
  if (params.page !== undefined) url.searchParams.set("page", String(params.page));
  if (params.page_size !== undefined) url.searchParams.set("page_size", String(params.page_size));
  if (params.search) url.searchParams.set("search", params.search);
  if (params.kuv_type) url.searchParams.set("kuv_type", params.kuv_type);
  if (params.has_red_flag) url.searchParams.set("has_red_flag", "true");
  if (params.sort_order) url.searchParams.set("sort_order", params.sort_order);

  const res = await fetch(url.toString());
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function fetchCompanyDetail(id: number): Promise<CompanyDetail> {
  const res = await fetch(`${API_BASE}/api/v1/companies/${id}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function fetchRedFlags(params: {
  page?: number;
  page_size?: number;
  flag_type?: string;
  severity?: string;
}): Promise<PaginatedRedFlags> {
  const url = new URL(`${API_BASE}/api/v1/red-flags`, window.location.origin);
  if (params.page !== undefined) url.searchParams.set("page", String(params.page));
  if (params.page_size !== undefined) url.searchParams.set("page_size", String(params.page_size));
  if (params.flag_type) url.searchParams.set("flag_type", params.flag_type);
  if (params.severity) url.searchParams.set("severity", params.severity);

  const res = await fetch(url.toString());
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function fetchGraph(companyId: number): Promise<GraphResponse> {
  const res = await fetch(`${API_BASE}/api/v1/graph/${companyId}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export async function fetchStats(): Promise<StatsResponse> {
  const res = await fetch(`${API_BASE}/api/v1/stats`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}