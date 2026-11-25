import axios from 'axios'
import MockAdapter from 'axios-mock-adapter'

const service = axios.create({ baseURL: '/api', timeout: 30000 })
const mock = new MockAdapter(service, { delayResponse: 10 })

let hit = false
mock.onPost(/\/auth\/login$/).reply((c) => {
  hit = true
  console.log('MOCK HIT. url=', JSON.stringify(c.url), 'baseURL=', JSON.stringify(c.baseURL))
  return [200, { code: 0, message: 'ok', data: { token: 'mock-token-1-123' } }]
})

try {
  const res = await service.post('/auth/login', { username: 'admin', password: 'admin123' })
  console.log('RESPONSE:', JSON.stringify(res.data))
  console.log('INTERCEPTED:', hit)
} catch (e) {
  console.log('ERROR:', e.message)
  console.log('INTERCEPTED:', hit)
}
