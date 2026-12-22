import request from '@/utils/request'

/** 我的成绩与绩点汇总 */
export function getMyScoresApi() {
  return request({
    url: '/api/scores/me',
    method: 'get'
  })
}

/** 管理员：成绩列表 */
export function listScoresApi(params = {}) {
  return request({
    url: '/api/scores',
    method: 'get',
    params
  })
}

/** 管理员：新增成绩 */
export function createScoreApi(data) {
  return request({
    url: '/api/scores',
    method: 'post',
    data
  })
}

/** 管理员：修改成绩 */
export function updateScoreApi(id, data) {
  return request({
    url: `/api/scores/${id}`,
    method: 'put',
    data
  })
}

/** 管理员：删除成绩 */
export function deleteScoreApi(id) {
  return request({
    url: `/api/scores/${id}`,
    method: 'delete'
  })
}
