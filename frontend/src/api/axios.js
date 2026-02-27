import axios from 'axios';

const BASE_URL = 'http://127.0.0.1:8000/api';

export const axiosPublic = axios.create({
    baseURL: BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    }
});

export const axiosPrivate = axios.create({
    baseURL: BASE_URL,
    headers: {
        'Content-Type': 'application/json',
    }
});

// Request interceptor to add JWT token
axiosPrivate.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('access');
        if (token) {
            config.headers['Authorization'] = `Bearer ${token}`;
        }
        return config;
    },
    (error) => Promise.reject(error)
);

// Response interceptor to handle token refresh
axiosPrivate.interceptors.response.use(
    (response) => response,
    async (error) => {
        const prevRequest = error?.config;
        if (error?.response?.status === 401 && !prevRequest?.sent) {
            prevRequest.sent = true;
            try {
                const refresh = localStorage.getItem('refresh');
                const response = await axiosPublic.post('/auth/token/refresh/', { refresh });
                localStorage.setItem('access', response.data.access);
                prevRequest.headers['Authorization'] = `Bearer ${response.data.access}`;
                return axiosPrivate(prevRequest);
            } catch (err) {
                // Refresh token expired, logout user
                localStorage.removeItem('access');
                localStorage.removeItem('refresh');
                localStorage.removeItem('user');
                window.location.href = '/login';
                return Promise.reject(err);
            }
        }
        return Promise.reject(error);
    }
);
