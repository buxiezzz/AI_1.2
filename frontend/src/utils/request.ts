import axios from 'axios'
import { ElMessage } from 'element-plus'

const service = axios.create({
  // 🚀 将 localhost 替换为当前访问的域名/IP，解决服务器部署连接问题
  baseURL: import.meta.env.VITE_API_URL || `http://${window.location.hostname}:8000/api`,
  timeout: 180000 // 3分钟，因为 Dify 算价可能慢
})

// 响应拦截
service.interceptors.response.use(
  response => response.data,
  error => {
    ElMessage.error(error.message || '网络请求出错')
    return Promise.reject(error)
  }
)

export default service
