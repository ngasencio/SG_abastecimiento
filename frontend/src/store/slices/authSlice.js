import { createSlice } from '@reduxjs/toolkit';

const initialState = {
    // Para demostración temporal por falta de MariaDB, auto-logeamos a un usuario jefe
    user: {
        nombre_completo: 'Jefe Abastecimiento',
        correo_electronico: 'jefe@saludosorno.cl',
        rol: 'JEFATURA_ABASTECIMIENTO'
    },
    token: 'mock-jwt-token',
    isAuthenticated: true,
    loading: false,
    error: null,
};

const authSlice = createSlice({
    name: 'auth',
    initialState,
    reducers: {
        loginStart(state) {
            state.loading = true;
            state.error = null;
        },
        loginSuccess(state, action) {
            state.loading = false;
            state.isAuthenticated = true;
            state.user = action.payload.user;
            state.token = action.payload.access;
            localStorage.setItem('access', action.payload.access);
            localStorage.setItem('refresh', action.payload.refresh);
            localStorage.setItem('user', JSON.stringify(action.payload.user));
        },
        loginFailure(state, action) {
            state.loading = false;
            state.error = action.payload;
            state.isAuthenticated = false;
        },
        logout(state) {
            state.user = null;
            state.token = null;
            state.isAuthenticated = false;
            localStorage.removeItem('access');
            localStorage.removeItem('refresh');
            localStorage.removeItem('user');
        },
    },
});

export const { loginStart, loginSuccess, loginFailure, logout } = authSlice.actions;

export default authSlice.reducer;
