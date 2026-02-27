import React from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import { logout } from '../../store/slices/authSlice';
import {
    LayoutDashboard, FileText, ShoppingCart, Activity,
    Box, Briefcase, FileCheck, Users, LogOut, Bell
} from 'lucide-react';
import './MainLayout.css';

const MainLayout = () => {
    const dispatch = useDispatch();
    const navigate = useNavigate();
    const { user } = useSelector((state) => state.auth);

    const handleLogout = () => {
        dispatch(logout());
        navigate('/login');
    };

    const navItems = [
        { path: '/dashboard', label: 'Dashboard', icon: <LayoutDashboard size={20} /> },
        { path: '/pac', label: 'Plan Anual (PAC)', icon: <Briefcase size={20} /> },
        { path: '/requerimientos', label: 'Requerimientos FSC', icon: <FileText size={20} /> },
        { path: '/compradores', label: 'Ges. Compradores', icon: <ShoppingCart size={20} /> },
        { path: '/contratos', label: 'Contratos', icon: <FileCheck size={20} /> },
        { path: '/bodegas', label: 'Bodegas', icon: <Box size={20} /> },
        { path: '/finanzas', label: 'Finanzas', icon: <Activity size={20} /> },
        { path: '/cumplimiento', label: 'Cumplimiento', icon: <Users size={20} /> },
    ];

    return (
        <div className="dashboard-layout">
            <aside className="sidebar pb-4">
                <div className="sidebar-header">
                    <div className="logo-container">
                        <div className="logo-icon text-gradient">+</div>
                        <div>
                            <h2 className="title">ERP Abastecimiento</h2>
                            <p className="subtitle">Servicio de Salud Osorno</p>
                        </div>
                    </div>
                </div>
                <nav className="sidebar-nav">
                    {navItems.map((item) => (
                        <NavLink
                            key={item.path}
                            to={item.path}
                            className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
                        >
                            {item.icon}
                            <span>{item.label}</span>
                        </NavLink>
                    ))}
                </nav>
            </aside>
            <main className="main-container">
                <header className="topbar glass-panel animate-fade-in">
                    <div className="topbar-search">
                        {/* Search Input Placeholder */}
                        <div className="search-box">
                            <span className="search-icon">🔍</span>
                            <input type="text" placeholder="Buscar procesos, solicitudes, contratos..." />
                        </div>
                    </div>
                    <div className="topbar-actions">
                        <button className="icon-btn notif-btn">
                            <Bell size={20} />
                            <span className="badge-dot"></span>
                        </button>
                        <div className="user-profile">
                            <div className="avatar">
                                {user?.nombre_completo?.charAt(0) || 'U'}
                            </div>
                            <div className="user-info">
                                <span className="user-name">{user?.nombre_completo || 'Usuario'}</span>
                                <span className="user-role">{user?.rol || 'Rol no definido'}</span>
                            </div>
                        </div>
                        <button onClick={handleLogout} className="icon-btn logout-btn" title="Cerrar sesión">
                            <LogOut size={20} />
                        </button>
                    </div>
                </header>
                <div className="main-content">
                    <Outlet />
                </div>
            </main>
        </div>
    );
};

export default MainLayout;
