import request from './request'

export const batteryApi = {
  list: () => request.get('/batteries'),
  get: (id) => request.get(`/batteries/${id}`),
  getHealth: (id) => request.get(`/batteries/${id}/health`),
}
