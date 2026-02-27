import React from 'react';
import { FileText, Plus } from 'lucide-react';

const FSCPage = () => {
    return (
        <div className="animate-fade-in">
            <header className="page-header">
                <div>
                    <h1 className="page-title">Requerimientos FSC</h1>
                    <p className="page-subtitle">Gestión de Formularios de Solicitud de Compra</p>
                </div>
                <div className="header-actions">
                    <button className="btn btn-primary">
                        <Plus size={18} />
                        Nuevo FSC
                    </button>
                </div>
            </header>

            <div className="card glass-panel mt-4" style={{ marginTop: '2rem' }}>
                <div style={{ padding: '3rem', textAlign: 'center', color: 'var(--text-muted)' }}>
                    <FileText size={48} style={{ opacity: 0.2, marginBottom: '1rem' }} />
                    <h2>Módulo en Construcción</h2>
                    <p>Aquí irá la tabla interactiva de todos los Formularios de Solicitud de Compra, con filtros por estado, requirente y opciones de aprobación.</p>
                </div>
            </div>
        </div>
    );
};

export default FSCPage;
