import request from '@/utils/request'

/** 可生成卡片的资料列表 */
export function listKbDocumentsApi() {
  return request({ url: '/api/flashcards/documents', method: 'get' })
}

/** AI 生成复习卡片 */
export function generateFlashcardsApi(data) {
  return request({ url: '/api/flashcards/generate', method: 'post', data })
}

/** 我的复习卡片列表 */
export function listFlashcardsApi() {
  return request({ url: '/api/flashcards', method: 'get' })
}

/** 复习打卡 */
export function reviewFlashcardApi(id, result) {
  return request({ url: `/api/flashcards/${id}/review`, method: 'post', data: { result } })
}

/** 撤销最近一次复习 */
export function undoFlashcardApi(id) {
  return request({ url: `/api/flashcards/${id}/undo`, method: 'post' })
}

/** 删除卡片 */
export function deleteFlashcardApi(id) {
  return request({ url: `/api/flashcards/${id}`, method: 'delete' })
}
