import { request } from './client'
import type { PetStage, PetStageAsset } from './types'

/** 成长阶段全集，固定为幼年/成年/完全体 */
export const PET_STAGES: PetStage[] = [1, 2, 3]

interface PetStageAssetListResponse {
  items?: Array<{ stage?: number; asset_path?: string | null }> | null
}

/** 读取三个阶段形象路径，始终按 1/2/3 顺序返回三条（缺失的按空串补齐） */
export async function fetchPetStageAssets(): Promise<PetStageAsset[]> {
  const data = await request<PetStageAssetListResponse>('/admin/pet-stage-assets')
  const items = Array.isArray(data.items) ? data.items : []
  return PET_STAGES.map((stage) => {
    const matched = items.find((item) => item && item.stage === stage)
    return { stage, asset_path: matched?.asset_path || '' }
  })
}

/** 保存单个阶段的形象路径 */
export async function updatePetStageAsset(
  stage: PetStage,
  assetPath: string,
): Promise<PetStageAsset> {
  return request<PetStageAsset>(`/admin/pet-stage-assets/${stage}`, {
    method: 'PUT',
    body: { asset_path: assetPath },
  })
}