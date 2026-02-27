import React, { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { useNavigate } from 'react-router-dom';
import { loginStart, loginSuccess, loginFailure } from '../../store/slices/authSlice';
import { axiosPublic } from '../../api/axios';
import { Activity, Lock, Mail, ArrowRight } from 'lucide-react';
import { toast } from 'react-toastify';
import './LoginPage.css';

const LoginPage = () => {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const dispatch = useDispatch();
    const navigate = useNavigate();
    const { loading } = useSelector((state) => state.auth);

    const handleSubmit = async (e) => {
        e.preventDefault();
        dispatch(loginStart());

        try {
            const response = await axiosPublic.post('/auth/token/', {
                correo_electronico: email,
                password: password,
            });

            dispatch(loginSuccess({
                access: response.data.access,
                refresh: response.data.refresh,
                user: response.data.usuario,
            }));

            toast.success('Bienvenido al sistema ERP');
            navigate('/dashboard');
        } catch (error) {
            console.error('Login error', error);
            dispatch(loginFailure(error.message));
            toast.error('Credenciales inválidas. Por favor intente nuevamente.');
        }
    };

    return (
        <div className="login-container">
            <div className="login-visual">
                <div className="visual-content animate-fade-in">
                    <div className="logo-brand glass-panel">
                        <Activity color="var(--primary)" size={48} />
                        <h1>SSO<span className="text-secondary text-gradient">ERP</span></h1>
                    </div>
                    <h2>Sistema Integrado de Gestión de Abastecimiento</h2>
                    <p>Centralización, transparencia y trazabilidad del ciclo completo de compras públicas para el Servicio de Salud Osorno.</p>
                </div>
            </div>

            <div className="login-form-container glass-panel animate-fade-in">
                <div className="form-wrapper">
                    <div className="form-header">
                        <h2>Iniciar Sesión</h2>
                        <p>Ingrese sus credenciales corporativas (SSO)</p>
                    </div>

                    <form onSubmit={handleSubmit} className="login-form">
                        <div className="input-group">
                            <label>Correo Electrónico</label>
                            <div className="input-with-icon">
                                <Mail size={18} className="icon" />
                                <input
                                    type="email"
                                    placeholder="nombre.apellido@saludosorno.cl"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    required
                                />
                            </div>
                        </div>

                        <div className="input-group mt-4">
                            <label>Contraseña</label>
                            <div className="input-with-icon">
                                <Lock size={18} className="icon" />
                                <input
                                    type="password"
                                    placeholder="••••••••••"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    required
                                />
                            </div>
                        </div>

                        <div className="form-actions">
                            <button
                                type="submit"
                                className="login-btn"
                                disabled={loading}
                            >
                                {loading ? 'Validando...' : (
                                    <>Ingresar al Sistema <ArrowRight size={18} /></>
                                )}
                            </button>
                            <a href="#" className="forgot-password">¿Necesita asistencia de Soporte TI?</a>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    );
};

export default LoginPage;
