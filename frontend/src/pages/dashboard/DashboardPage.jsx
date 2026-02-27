import React, { useEffect, useState } from 'react';
import { useSelector } from 'react-redux';
import {
    FileText, ShoppingCart, Activity, FileCheck,
    TrendingUp, Clock, AlertTriangle, CheckCircle
} from 'lucide-react';
import { axiosPrivate } from '../../api/axios';
import { toast } from 'react-toastify';
import './Dashboard.css';

const DashboardPage = () => {
    const { user } = useSelector((state) => state.auth);
    const [stats, setStats] = useState({
        pendientesFSC: 0,
        contratosAlerta: 0,
        facturasPorVencer: 0,
        comprasActivas: 0,
    });
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        // Simulación de carga de estadísticas inicial...
        // Aquí se conectará con los endpoints del backend que creamos previamente.
        const fetchDashboardData = async () => {
            try {
                // Para efectos de DEMO inicial hasta que MariaDB esté encendida:
                setTimeout(() => {
                    setStats({
                        pendientesFSC: 12,
                        contratosAlerta: 3,
                        facturasPorVencer: 5,
                        comprasActivas: 27,
                    });
                    setLoading(false);
                }, 1000);
            } catch (error) {
                toast.error("Error al cargar datos del tablero principal");
                setLoading(false);
            }
        };

        fetchDashboardData();
    }, []);

    const statCards = [
        { title: 'Requerimientos Pendientes', value: stats.pendientesFSC, icon: <FileText size={24} />, color: 'var(--info)' },
        { title: 'Contratos con Alerta', value: stats.contratosAlerta, icon: <AlertTriangle size={24} />, color: 'var(--warning)' },
        { title: 'Facturas Próximas a Vencer', value: stats.facturasPorVencer, icon: <Clock size={24} />, color: 'var(--danger)' },
        { title: 'Compras Activas', value: stats.comprasActivas, icon: <ShoppingCart size={24} />, color: 'var(--secondary)' },
    ];

    return (
        <div className="dashboard-page animate-fade-in">
            <header className="page-header">
                <div>
                    <h1 className="page-title">Bienvenido, {user?.nombre_completo || 'Usuario'}</h1>
                    <p className="page-subtitle">Resumen general de su gestión de abastecimiento</p>
                </div>
                <div className="header-actions">
                    <button className="btn btn-primary">
                        <TrendingUp size={18} />
                        Reporte Ejecutivo
                    </button>
                </div>
            </header>

            {loading ? (
                <div className="loading-state">Cargando métricas...</div>
            ) : (
                <>
                    <section className="stats-grid">
                        {statCards.map((stat, idx) => (
                            <div key={idx} className="stat-card card glass-panel">
                                <div className="stat-icon" style={{ backgroundColor: `${stat.color}15`, color: stat.color }}>
                                    {stat.icon}
                                </div>
                                <div className="stat-info">
                                    <h3>{stat.value}</h3>
                                    <p>{stat.title}</p>
                                </div>
                            </div>
                        ))}
                    </section>

                    <div className="dashboard-panels">
                        <section className="dashboard-panel card glass-panel">
                            <div className="panel-header">
                                <h2>Mis Tareas Pendientes</h2>
                                <button className="btn btn-outline btn-sm">Ver Todas</button>
                            </div>
                            <div className="panel-content">
                                <ul className="task-list">
                                    <li className="task-item">
                                        <div className="task-icon waiting"><Clock size={16} /></div>
                                        <div className="task-details">
                                            <h4>FSC-2026-00045</h4>
                                            <p>Aprobación Jefatura requerida (Equipos Médicos)</p>
                                        </div>
                                        <span className="task-date">Hace 2 horas</span>
                                    </li>
                                    <li className="task-item">
                                        <div className="task-icon alert"><AlertTriangle size={16} /></div>
                                        <div className="task-details">
                                            <h4>Contrato CT-890</h4>
                                            <p>Vencimiento próximo en 45 días</p>
                                        </div>
                                        <span className="task-date">Hace 1 día</span>
                                    </li>
                                    <li className="task-item">
                                        <div className="task-icon success"><CheckCircle size={16} /></div>
                                        <div className="task-details">
                                            <h4>Recepción Conforme</h4>
                                            <p>Factura #778891 de Insumos SA</p>
                                        </div>
                                        <span className="task-date">Vence hoy</span>
                                    </li>
                                </ul>
                            </div>
                        </section>

                        <section className="dashboard-panel card glass-panel">
                            <div className="panel-header">
                                <h2>Actividad Reciente</h2>
                            </div>
                            <div className="panel-content">
                                <div className="activity-timeline">
                                    <div className="timeline-item">
                                        <div className="timeline-dot bg-success"></div>
                                        <div className="timeline-content">
                                            <h4>FSC-2026-00042 Autorizado</h4>
                                            <p>Por Jefatura de Abastecimiento</p>
                                            <span>09:45 AM</span>
                                        </div>
                                    </div>
                                    <div className="timeline-item">
                                        <div className="timeline-dot bg-info"></div>
                                        <div className="timeline-content">
                                            <h4>Licitación Publicada en Mercado Público</h4>
                                            <p>ID MP: 750247-45-LP26 vinculada exitosamente</p>
                                            <span>Ayer, 16:30</span>
                                        </div>
                                    </div>
                                    <div className="timeline-item">
                                        <div className="timeline-dot bg-warning"></div>
                                        <div className="timeline-content">
                                            <h4>Entrada de Inventario (Droguería)</h4>
                                            <p>Recepción de 5.000 unidades de Paracetamol</p>
                                            <span>Ayer, 11:15</span>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </section>
                    </div>
                </>
            )}
        </div>
    );
};

export default DashboardPage;
