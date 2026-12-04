import { request, requestForm, uploadFile } from './request'

export interface Child {
  id: string
  nickname: string
  grade: string
  subject: string
  status: string
}

export interface ConsentStatus {
  version: string
  required: boolean
  agreed: boolean
  agreed_at: string | null
}

export interface QuestionBrief {
  id: string
  question_type: string
  difficulty: number
  stem: string
  options: Record<string, string> | null
  source: 'admin' | 'parent' | 'generated'
  is_parent_pending: boolean
  tutoring_available: boolean
}

export interface AccountBrief {
  id: string
  nickname: string | null
  pin_set: boolean
}

export interface ParentModeResult {
  parent_mode_token: string
  token_type: string
  expires_in: number
}

export interface PinSetResult {
  pin_set: boolean
}

export interface StatsOverview {
  window: string
  task_completion: { completed: number; total: number; rate: number }
  accuracy: { first_rate: number; final_rate: number; total_answered: number }
  effective_learning: { answers: number; independent_corrections: number }
  tutoring: { today_used: number; daily_limit: number; remaining: number }
  wrong_question_count: number
}

export interface KnowledgePerformance {
  knowledge_point_id: string
  name: string
  total_answered: number
  first_rate: number
  final_rate: number
  wrong_count: number
}

export interface LearningSummary {
  summary: string
  suggestions: string[]
  generated_by: 'rule' | 'llm'
  degraded: boolean
  generated_at: string
  based_on: { task_count: number; answer_count: number; wrong_count: number }
}

export interface TutoringSessionSummary {
  id: string
  started_at: string
  ended_at: string | null
  match_type: string
  knowledge_point_id: string | null
  turn_count: number
  is_degraded: boolean
  summary_excerpt: string | null
}

export interface ParentTutoringSummary {
  id: string
  started_at: string
  ended_at: string | null
  question_excerpt: string | null
  ask_types: string[]
  hint_steps: Array<{ step_no: number; summary: string | null }>
  is_degraded: boolean
}

export interface FeedbackItem {
  id: string
  target_type: string
  question_id: string | null
  tutoring_session_id: string | null
  content: string
  status: 'pending' | 'processed'
  reply_text: string | null
  created_at: string
  handled_at: string | null
}

export interface ActivityEvent {
  event_type: 'task' | 'answer' | 'tutoring' | 'reward'
  occurred_at: string
  summary: string
  ref_type: string
  ref_id: string
}

export interface TutoringRecognition {
  stem?: string
  numbers?: string[]
  symbols?: string[]
  handwriting_answer?: string | null
  diagram_relations?: string[]
  uncertain_fields?: string[]
}

export interface TutoringSessionData {
  session_id: string
  status: string
  match_type: string
  question_id: string | null
  knowledge_point_id: string | null
  confirmed_text: string | null
  recognized_text?: string | null
  is_degraded: boolean
  started_at: string
  ended_at: string | null
  image_url: string | null
  recognition: TutoringRecognition | null
}

export interface TutoringTurn {
  id: string
  turn_no: number
  speaker: 'student' | 'tutor'
  ask_type: 'text' | 'voice' | null
  transcript_text: string | null
  transcript_confirmed: boolean
  content_text: string | null
  step_no: number | null
  is_degraded: boolean
  audio_url: string | null
  reply_audio_url: string | null
}

export interface TutoringSessionDetail {
  session: TutoringSessionData
  turns: TutoringTurn[]
}

export interface TutoringTurnResult {
  turn_id: string
  turn_no: number
  ask_type: 'text' | 'voice'
  transcript_text: string | null
  transcript_confirmed: boolean
  requires_confirmation: boolean
  follow_up_remaining: number
  daily_quota: { limit: number; used: number; remaining: number }
}

export interface TutorReplyResult {
  turns: TutoringTurn[]
  degraded: boolean
  follow_up_remaining: number
  daily_quota: { limit: number; used: number; remaining: number }
}

export interface TaskTemplate {
  practice_count: number
  review_count: number
  knowledge_point_ids: string[]
  updated_at: string
}

export interface TaskItem {
  id: string
  item_type: 'practice' | 'review'
  item_seq: number
  status: 'pending' | 'completed' | 'skipped'
  question: QuestionBrief | null
}

export interface TodayTask {
  id: string
  task_date: string
  status: 'not_started' | 'in_progress' | 'completed' | 'expired'
  practice_count: number
  review_count: number
  completed_count: number
  total_count: number
  estimated_minutes: number
  base_reward_status: 'none' | 'claimable' | 'claimed'
  extra_reward_status: 'none' | 'claimable' | 'claimed'
  completed_at: string | null
  pet_name: string
  items: TaskItem[]
}

export interface Progress {
  points_balance: number
  pet_name: string
  today: { completed: number; total: number }
  pet_stage: number | null
  badges: { claimed: number; total: number }
}

export interface KnowledgePoint {
  id: string
  code: string
  name: string
  description: string | null
  sort_order: number
}

export interface Material {
  id: string
  title: string
  content: string
  version: number
  updated_at: string
}

export interface PageData<T> {
  items: T[]
  page: number
  page_size: number
  total: number
}

export interface SubmitResult {
  attempt_no: number
  is_correct: boolean
  correct_answer: string
  explanation: string
  task: {
    completed_count: number
    total_count: number
    status: string
    base_reward_status: string
    extra_reward_status: string
  }
  wrong_question: { id: string; status: string } | null
}

export interface RewardClaimResult {
  reward_type: string
  points_granted: number
  balance_after: number
  ledger_entry_id: string | null
  daily_points_used: number
  daily_points_cap: number
  task: { base_reward_status: string; extra_reward_status: string }
}

export interface LedgerEntry {
  id: string
  change_amount: number
  balance_after: number
  source_type: string
  note: string
  created_at: string
}

export interface WrongQuestionSummary {
  id: string
  question: { id: string; question_type: string; stem: string } | null
  knowledge_point_id: string
  status: string
  first_wrong_at: string
  mastered_at: string | null
  review_count: number
}

export interface AnswerView {
  id: string
  attempt_no: number
  answer_text: string
  is_correct: boolean
  answer_source: string
  answered_at: string
}

export interface WrongQuestionDetail {
  id: string
  question: {
    id: string
    question_type: string
    stem: string
    options: Record<string, string> | null
  }
  knowledge_point: { id: string }
  first_answer: AnswerView | null
  latest_answer: AnswerView | null
  correct_answer: string
  explanation: string
  status: string
  first_wrong_at: string
  mastered_at: string | null
  review_count: number
}

export interface Pet {
  id: string
  name: string
  growth_value: number
  stage: number
  stage_name: string
  pet_skin_id: string
  skin_code: string | null
  /** 当前阶段形象素材相对路径，如 "pets/dragon/s2.png" */
  stage_asset_path: string
  /** 配饰素材相对路径，如 "pets/accessories/halo.png"；无配饰为 null */
  accessory_path: string | null
  next_stage_threshold: number | null
  points_balance: number
  feed_points_cost: number
  feed_growth_value: number
  adopted_at: string
}

export interface PetSkin {
  id: string
  code: string
  name: string
  /** 配饰路径（"原样"为空字符串） */
  asset_path: string
  /** 三阶段形象路径 */
  stage_assets: { '1': string; '2': string; '3': string }
}

export interface PetActionResult {
  pet: Pet
  points_change: number
  balance_after: number
  growth_delta: number
  ledger_entry_id: string | null
}

export interface BadgeItem {
  id: string
  code: string
  name: string
  description: string | null
  status: string
  reward_points: number
  claimed_at: string | null
  claimable: boolean
}

export interface BadgeClaimResult {
  badge_id: string
  status: string
  points_granted: number
  balance_after: number
  ledger_entry_id: string | null
}

export interface LoginResult {
  access_token: string
  token_type: string
  expires_in: number
  account: AccountBrief
  children: Child[]
  consent: ConsentStatus
}

export interface MeResult {
  account: AccountBrief
  children: Child[]
  consent: ConsentStatus
  mode: string
}

export const api = {
  login: (code: string) =>
    request<LoginResult>({
      url: '/auth/wechat/login',
      method: 'POST',
      data: { code },
      auth: false,
    }),

  me: () => request<MeResult>({ url: '/auth/me' }),

  enterParentMode: (pin: string) =>
    request<ParentModeResult>({
      url: '/auth/parent-mode',
      method: 'POST',
      data: { pin },
    }),

  setParentPin: (newPin: string, oldPin?: string) =>
    request<PinSetResult>({
      url: '/auth/parent-pin',
      method: 'POST',
      data: { new_pin: newPin, old_pin: oldPin || null },
    }),

  updateChild: (childId: string, nickname: string) =>
    request<Child>({
      url: `/parent/children/${childId}`,
      method: 'PATCH',
      data: { nickname },
      authMode: 'parent',
    }),

  consentAgree: (version: string) =>
    request<{ id: string; consent_version: string; agreed_at: string }>({
      url: '/consents',
      method: 'POST',
      data: { version },
    }),

  createChild: (nickname: string) =>
    request<Child>({ url: '/children', method: 'POST', data: { nickname } }),

  progress: (childId: string) =>
    request<Progress>({ url: `/children/${childId}/progress` }),

  openToday: (childId: string) =>
    request<{ task: TodayTask }>({
      url: `/children/${childId}/tasks/today/open`,
      method: 'POST',
      data: {},
    }),

  todayTask: (childId: string) =>
    request<{ task: TodayTask }>({ url: `/children/${childId}/tasks/today` }),

  knowledgePoints: () =>
    request<PageData<KnowledgePoint>>({
      url: '/knowledge-points?page=1&page_size=50',
    }),

  materials: (knowledgePointId: string) =>
    request<PageData<Material>>({
      url: `/knowledge-points/${knowledgePointId}/materials?page=1&page_size=20`,
    }),

  submitAnswer: (childId: string, taskItemId: string, answerText: string, key: string) =>
    request<SubmitResult>({
      url: `/children/${childId}/task-items/${taskItemId}/answers`,
      method: 'POST',
      data: { answer_text: answerText },
      header: { 'Idempotency-Key': key },
    }),

  claimReward: (childId: string, taskId: string, rewardType: 'basic' | 'extra', key: string) =>
    request<RewardClaimResult>({
      url: `/children/${childId}/tasks/${taskId}/rewards/claim`,
      method: 'POST',
      data: { reward_type: rewardType },
      header: { 'Idempotency-Key': key },
    }),

  ledger: (childId: string) =>
    request<PageData<LedgerEntry>>({
      url: `/children/${childId}/points/ledger?page=1&page_size=30`,
    }),

  wrongQuestions: (childId: string, status?: string) => {
    const query = status ? `?status=${status}&page=1&page_size=50` : '?page=1&page_size=50'
    return request<PageData<WrongQuestionSummary>>({
      url: `/children/${childId}/wrong-questions${query}`,
    })
  },

  wrongDetail: (childId: string, wrongId: string) =>
    request<WrongQuestionDetail>({
      url: `/children/${childId}/wrong-questions/${wrongId}`,
    }),

  pet: (childId: string) => request<Pet>({ url: `/children/${childId}/pet` }),

  adoptPet: (childId: string, name: string) =>
    request<Pet>({
      url: `/children/${childId}/pet`,
      method: 'POST',
      data: { name },
    }),

  petSkins: (childId: string) =>
    request<{ default_name: string; items: PetSkin[] }>({
      url: `/children/${childId}/pet/skins`,
    }),

  petAction: (
    childId: string,
    payload: { action_type: 'feed' | 'touch' | 'skin'; pet_skin_id?: string },
  ) =>
    request<PetActionResult>({
      url: `/children/${childId}/pet/actions`,
      method: 'POST',
      data: payload,
    }),

  badges: (childId: string) =>
    request<PageData<BadgeItem>>({
      url: `/children/${childId}/badges?page=1&page_size=20`,
    }),

  claimBadge: (childId: string, badgeId: string, key: string) =>
    request<BadgeClaimResult>({
      url: `/children/${childId}/badges/${badgeId}/claim`,
      method: 'POST',
      header: { 'Idempotency-Key': key },
    }),

  parentStatsOverview: (childId: string, window = '7d') =>
    request<StatsOverview>({
      url: `/parent/children/${childId}/stats/overview?window=${window}`,
      authMode: 'parent',
    }),

  parentKnowledgePoints: () =>
    request<PageData<KnowledgePoint>>({
      url: '/knowledge-points?page=1&page_size=50',
      authMode: 'parent',
    }),

  parentKnowledgePerformance: (childId: string, window = '7d') =>
    request<PageData<KnowledgePerformance>>({
      url: `/parent/children/${childId}/stats/knowledge-points?window=${window}&page=1&page_size=50`,
      authMode: 'parent',
    }),

  parentLearningSummary: (childId: string, window = '7d') =>
    request<LearningSummary>({
      url: `/parent/children/${childId}/learning-summary?window=${window}`,
      authMode: 'parent',
    }),

  parentActivity: (
    childId: string,
    params: { from?: string; to?: string; type?: string; page?: number; page_size?: number } = {},
  ) => {
    const query: string[] = []
    if (params.from) query.push(`from=${encodeURIComponent(params.from)}`)
    if (params.to) query.push(`to=${encodeURIComponent(params.to)}`)
    if (params.type) query.push(`type=${params.type}`)
    query.push(`page=${params.page || 1}`)
    query.push(`page_size=${params.page_size || 20}`)
    return request<PageData<ActivityEvent>>({
      url: `/parent/children/${childId}/activity?${query.join('&')}`,
      authMode: 'parent',
    })
  },

  parentTutoringSessions: (childId: string) =>
    request<PageData<TutoringSessionSummary>>({
      url: `/parent/children/${childId}/tutoring-sessions?page=1&page_size=20`,
      authMode: 'parent',
    }),

  parentTutoringSummary: (childId: string, sessionId: string) =>
    request<ParentTutoringSummary>({
      url: `/parent/children/${childId}/tutoring-sessions/${sessionId}/summary`,
      authMode: 'parent',
    }),

  parentWrongQuestions: (childId: string, status?: string) => {
    const query = status ? `?status=${status}&page=1&page_size=20` : '?page=1&page_size=20'
    return request<PageData<WrongQuestionSummary>>({
      url: `/children/${childId}/wrong-questions${query}`,
      authMode: 'parent',
    })
  },

  parentFeedbackList: (childId: string) =>
    request<PageData<FeedbackItem>>({
      url: `/parent/children/${childId}/feedback?page=1&page_size=20`,
      authMode: 'parent',
    }),

  parentCreateFeedback: (
    childId: string,
    payload: {
      target_type: 'question' | 'tutoring' | 'other'
      question_id?: number
      tutoring_session_id?: number
      content: string
    },
  ) =>
    request<{ id: string; target_type: string; status: string; created_at: string }>({
      url: `/parent/children/${childId}/feedback`,
      method: 'POST',
      data: payload,
      authMode: 'parent',
    }),

  parentTaskTemplate: (childId: string) =>
    request<TaskTemplate>({
      url: `/parent/children/${childId}/task-template`,
      authMode: 'parent',
    }),

  saveParentTaskTemplate: (
    childId: string,
    payload: { practice_count: number; review_count: number; knowledge_point_ids: string[] },
  ) =>
    request<TaskTemplate>({
      url: `/parent/children/${childId}/task-template`,
      method: 'PUT',
      data: {
        practice_count: payload.practice_count,
        review_count: payload.review_count,
        knowledge_point_ids: payload.knowledge_point_ids.map(Number),
      },
      authMode: 'parent',
    }),

  rebuildToday: (childId: string) =>
    request<{ task: TodayTask }>({
      url: `/parent/children/${childId}/tasks/today/rebuild`,
      method: 'POST',
      data: {},
      authMode: 'parent',
    }),

  createTutoringSession: (childId: string, filePath: string) =>
    uploadFile<TutoringSessionData>(
      `/children/${childId}/tutoring/sessions`,
      filePath,
      'image',
    ),

  confirmTutoringSession: (
    childId: string,
    sessionId: string,
    confirmedText: string,
  ) =>
    request<{
      session_id: string
      confirmed_text: string
      match_type: string
      question_id: string | null
      knowledge_point_id: string | null
      question: { id: string; stem: string } | null
    }>({
      url: `/children/${childId}/tutoring/sessions/${sessionId}/confirm`,
      method: 'PATCH',
      data: { confirmed_text: confirmedText },
    }),

  tutoringSession: (childId: string, sessionId: string) =>
    request<TutoringSessionDetail>({
      url: `/children/${childId}/tutoring/sessions/${sessionId}`,
    }),

  createTextTutoringTurn: (childId: string, sessionId: string, text: string) =>
    requestForm<TutoringTurnResult>(
      `/children/${childId}/tutoring/sessions/${sessionId}/student-turns`,
      { ask_type: 'text', text },
    ),

  createVoiceTutoringTurn: (
    childId: string,
    sessionId: string,
    filePath: string,
  ) =>
    uploadFile<TutoringTurnResult>(
      `/children/${childId}/tutoring/sessions/${sessionId}/student-turns`,
      filePath,
      'audio',
      { ask_type: 'voice' },
    ),

  confirmTutoringTranscript: (
    childId: string,
    turnId: string,
    transcriptText: string,
  ) =>
    request<{
      turn_id: string
      transcript_text: string
      transcript_confirmed: boolean
    }>({
      url: `/children/${childId}/tutoring/turns/${turnId}/transcript`,
      method: 'PATCH',
      data: { transcript_text: transcriptText, confirmed: true },
    }),

  tutorReplies: (childId: string, sessionId: string, sourceTurnId: string) =>
    request<TutorReplyResult>({
      url: `/children/${childId}/tutoring/sessions/${sessionId}/tutor-replies`,
      method: 'POST',
      data: { source_turn_id: Number(sourceTurnId) },
    }),

  endTutoringSession: (childId: string, sessionId: string) =>
    request<{ session_id: string; status: string; ended_at: string | null }>({
      url: `/children/${childId}/tutoring/sessions/${sessionId}/end`,
      method: 'POST',
      data: {},
    }),
}
