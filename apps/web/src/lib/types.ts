export type SkillRef = { name: string; required: boolean };

export type Job = {
  id: number;
  title: string;
  company: string | null;
  url: string;
  source_key: string;
  source_name: string;
  source_attribution?: string;
  location: string | null;
  is_remote: boolean | null;
  posted_at: string | null;
  first_seen?: string | null;
  last_seen?: string | null;
  removed?: boolean;
  role_family: string | null;
  seniority: string | null;
  salary_min: number | null;
  salary_max: number | null;
  salary_currency: string | null;
  salary_period: string | null;
  skills?: SkillRef[];
  snippet?: string;
};

export type JobDetail = Job & { description: string | null };
export type JobPage = { items: Job[]; total: number; page: number; page_size: number };

export type Stats = {
  jobs_total: number;
  jobs_active: number;
  jobs_tech_active: number;
  jobs_indexed: number;
  sources_active: number;
  skills_tracked: number;
  snapshot_days: number;
  first_snapshot: string | null;
  last_update: string | null;
};

export type MatchResult = {
  job: Job;
  match_percent: number;
  rank_score: number;
  method: string;
  matched_skills: SkillRef[];
  missing_skills: SkillRef[];
  reasons: string[];
  signals: Record<string, number>;
};

export type MatchResponse = {
  profile_skills: string[];
  unrecognised_skills: string[];
  method: string;
  available_methods: string[];
  results: MatchResult[];
  notice: string | null;
};

export type SkillGap = {
  role_family: string | null;
  threshold: number;
  jobs_considered: number;
  low_sample_warning: boolean;
  eligible_now: number;
  marginal: { skill: string; jobs_unlocked: number; jobs_requiring: number }[];
  path: { skill: string; jobs_unlocked: number; cumulative_eligible: number }[];
  unrecognised_skills: string[];
};

export type RoleFamily = { key: string; label: string; jobs: number };
export type TaxonomySkill = { name: string; category: string; aliases: string[] };

export type SourceInfo = {
  key: string;
  name: string;
  homepage: string;
  terms_url: string;
  attribution: string;
  enabled: boolean;
  active_jobs: number;
  last_success: string | null;
  last_status: string | null;
  last_message: string | null;
  last_zero_flag: boolean | null;
};

export type Overview = {
  jobs_indexed?: number;
  top_skills?: { skill: string; jobs: number; share: number }[];
  role_families?: Record<string, number>;
  seniority?: Record<string, number>;
  sources?: Record<string, number>;
  jobs_with_salary?: number;
  generated_at?: string | null;
};

export type Trends = {
  days: string[];
  jobs_per_day?: number[];
  series: { skill: string; points: { day: string; share: number; jobs: number }[] }[];
  n_days: number;
  notice: string | null;
};

export type Cooccurrence = {
  nodes: { id: string; jobs: number; category: string }[];
  edges: { source: string; target: string; count: number; lift: number }[];
  min_support?: number;
};

export type Clusters = {
  status: string;
  k?: number;
  silhouette?: number;
  n_jobs?: number;
  min_jobs_needed?: number;
  jobs_with_2plus_skills?: number;
  clusters: {
    id: number;
    size: number;
    label: string;
    top_skills: { skill: string; share: number }[];
    role_families: Record<string, number>;
  }[];
  points: { x: number; y: number; cluster: number; title: string }[];
};

export type Salary = {
  n: number;
  note?: string;
  by_currency: {
    currency: string;
    n: number;
    median: number;
    by_role_family: { role_family: string; n: number; p25: number; median: number; p75: number }[];
    histogram: { from: number; to: number; count: number }[];
  }[];
};

export type Breakdowns = {
  top_companies?: { name: string; jobs: number }[];
  top_locations?: { name: string; jobs: number }[];
  remote_share?: number | null;
};

export type EvalBlock = { status: string; reason?: string };
export type Evaluation = {
  generated_at: string | null;
  skills: EvalBlock & {
    n_documents?: number;
    methods?: Record<string, Record<string, number>>;
  };
  matching: EvalBlock & {
    n_queries?: number;
    n_judgements?: number;
    methods?: Record<string, Record<string, number | string | boolean>>;
  };
};
