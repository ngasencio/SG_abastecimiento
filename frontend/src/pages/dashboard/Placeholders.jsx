import React from 'react';
import { Briefcase, ShoppingCart, FileCheck, Box, Activity, Users } from 'lucide-react';

export const PACPage = () => (
    <PlaceholderPage title="Plan Anual de Compras (PAC)" icon={<Briefcase size={48} />} desc="Visualizador y Editor del PAC Institucional" />
);

export const CompradoresPage = () => (
    <PlaceholderPage title="Gestión de Compradores" icon={<ShoppingCart size={48} />} desc="Asignaciones, Integración con Mercado Público e Hitos de Licitaciones" />
);

export const ContratosPage = () => (
    <PlaceholderPage title="Contratos y Garantías" icon={<FileCheck size={48} />} desc="Administración de Contratos, Saldos, Alertas de Vencimiento y Multas" />
);

export const BodegasPage = () => (
    <PlaceholderPage title="Inventario y Bodegas" icon={<Box size={48} />} desc="Control de Stock, Entradas/Salidas, Lotes, FEFO/LIFO/FIFO (Droguería, Inversiones, General)" />
);

export const FinanzasPage = () => (
    <PlaceholderPage title="Finanzas (DTE/SIGFE)" icon={<Activity size={48} />} desc="Vencimientos de Recepción Conforme y Alertas Ley de Pago Oportuno (30 días)" />
);

export const CumplimientoPage = () => (
    <PlaceholderPage title="Cumplimiento Normativo" icon={<Users size={48} />} desc="Estado de Declaración de Intereses y Patrimonio (DIP) y Reclamos de MP" />
);

// Componente genérico para re-usar el diseño "En Construcción"
const PlaceholderPage = ({ title, icon, desc }) => (
    <div className="animate-fade-in">
        <header className="page-header">
            <div>
                <h1 className="page-title">{title}</h1>
                <p className="page-subtitle">{desc}</p>
            </div>
        </header>

        <div className="card glass-panel mt-4" style={{ marginTop: '2rem' }}>
            <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-muted)' }}>
                <div style={{ opacity: 0.2, marginBottom: '1rem' }}>{icon}</div>
                <h2>Módulo en Preparación</h2>
                <p>Las tablas interactivas, conexión al backend y acciones de este módulo están bajo desarrollo.</p>
            </div>
        </div>
    </div>
);
