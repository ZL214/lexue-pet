export interface PageData<T> {
  items: T[]
  page: number
  page_size: number
  total: number
}

export interface AdminInfo {
  id: string
  username?: string
  display_name: string
  status?: string
}

export interface KnowledgePoint {
  id: string
  code: string
  name: string
  description: string | null
  sort_order: number
  status: 'active' | 'disabled'
  created_at?: string
  updated_at?: string
}

export interface Material {
  id: string
  knowledge_point_id: string
  title: string
  status: 'draft' | 'pending' | 'approved' | 'disabled'
  version: number
  index_status: 'pending' | 'indexed' | 'failed'
  reviewed_by_admin_id: string | null
  reviewed_at: string | null
  indexed_at: string | null
  created_at: string
  updated_at: string
  content?: string
}

export interface AdminQuestion {
  id: string
  knowledge_point_id: string
  question_type: 'oral' | 'choice' | 'judge' | 'vertical' | 'application'
  difficulty: number
  stem: string
  options?: Record<string, string> | null
  standard_answer?: string
  explanation?: string
  tutoring_only?: number
  status: 'draft' | 'pending' | 'approved' | 'offline' | 'rejected' | 'withdrawn'
  version: number
  source?: 'admin' | 'parent' | 'generated'
  created_by_admin_id?: string | null
  created_by_parent_id?: string | null
  owner_child_id?: string | null
  child_nickname?: string | null
  reviewed_by_admin_id?: string | null
  reviewed_at?: string | null
  review_note?: string | null
  created_at?: string
  updated_at: string
}

export interface RuleConfigItem {
  config_group: string
  config_key: string
  config_value: unknown
  description: string | null
  updated_at: string
}

export interface BadgeItem {
  id: string
  code: string
  name: string
  description: string | null
  condition: { type: string; operator: string; value: number }
  reward_points: number
  icon_path: string | null
  status: 'active' | 'disabled'
  sort_order: number
}

export interface PetSkinItem {
  id: string
  code: string
  name: string
  asset_path: string
  status: 'active' | 'disabled'
  sort_order: number
}

/** 成长阶段：1 幼年 / 2 成年 / 3 完全体 */
export type PetStage = 1 | 2 | 3

export interface PetStageAsset {
  stage: PetStage
  asset_path: string
}

export interface FeedbackItem {
  id: string
  parent_id: string
  child_id: string
  target_type: 'question' | 'tutoring' | 'other'
  question_id: string | null
  tutoring_session_id: string | null
  content: string
  status: 'pending' | 'processed'
  reply_text: string | null
  created_at: string
  handled_at: string | null
}

export interface AiCallLogItem {
  id: string
  request_id: string | null
  child_id: string | null
  tutoring_session_id: string | null
  call_type: string
  provider: string
  model: string | null
  status: 'success' | 'degraded' | 'failed'
  latency_ms: number | null
  error_code: string | null
  created_at: string
}

export interface AuditLogItem {
  id: string
  actor_type: string
  actor_id: string | null
  action_type: string
  target_type: string
  target_id: string | null
  outcome: 'success' | 'denied' | 'failed'
  request_id: string | null
  detail: unknown
  created_at: string
}

export interface TutoringTurn {
  turn_no: number
  speaker: 'student' | 'tutor'
  ask_type: string | null
  transcript_text: string | null
  content_text: string | null
  step_no: number | null
  is_degraded: boolean
}

export interface TutoringDetail {
  id: string
  child_id: string
  question_id: string | null
  knowledge_point_id: string | null
  match_type: string
  status: string
  confirmed_text: string | null
  is_degraded: boolean
  started_at: string
  ended_at: string | null
  turns: TutoringTurn[]
}
