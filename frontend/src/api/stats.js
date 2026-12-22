import request from '@/utils/request'

/** 我的学习数据汇总 */
export function getMyStatsApi() {
  return request({ url: '/api/stats/me', method: 'get' })
}
