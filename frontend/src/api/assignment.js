import request from '@/utils/request'

/** 我的作业列表 */
export function listMyAssignmentsApi() {
  return request({
    url: '/api/assignments',
    method: 'get'
  })
}

/** 完成 / 取消完成作业 */
export function toggleAssignmentApi(id, status) {
  return request({
    url: `/api/assignments/${id}/status`,
    method: 'put',
    data: { status }
  })
}

/** 管理员：作业列表 */
export function listAssignmentsApi(params = {}) {
  return request({
    url: '/api/assignments/all',
    method: 'get',
    params
  })
}

/** 管理员：新增作业 */
export function createAssignmentApi(data) {
  return request({
    url: '/api/assignments',
    method: 'post',
    data
  })
}

/** 管理员：更新作业 */
export function updateAssignmentApi(id, data) {
  return request({
    url: `/api/assignments/${id}`,
    method: 'put',
    data
  })
}

/** 管理员：删除作业 */
export function deleteAssignmentApi(id) {
  return request({
    url: `/api/assignments/${id}`,
    method: 'delete'
  })
}
