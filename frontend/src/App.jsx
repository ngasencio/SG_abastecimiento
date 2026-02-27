import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { ToastContainer } from 'react-toastify';
import 'react-toastify/dist/ReactToastify.css';
import { useSelector } from 'react-redux';

// Layouts
import MainLayout from './components/layout/MainLayout';
// Pages
import LoginPage from './pages/auth/LoginPage';
import DashboardPage from './pages/dashboard/DashboardPage';
import FSCPage from './pages/dashboard/FSCPage';
import { PACPage, CompradoresPage, ContratosPage, BodegasPage, FinanzasPage, CumplimientoPage } from './pages/dashboard/Placeholders';

// Protege rutas para usuarios autenticados
const ProtectedRoute = ({ children }) => {
  const { isAuthenticated } = useSelector((state) => state.auth);
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return children;
};

// Rutas públicas, redirige si ya está autenticado
const PublicRoute = ({ children }) => {
  const { isAuthenticated } = useSelector((state) => state.auth);
  if (isAuthenticated) return <Navigate to="/dashboard" replace />;
  return children;
};

function App() {
  return (
    <Router>
      <div className="app-container">
        <ToastContainer position="top-right" autoClose={3000} theme="colored" />
        <Routes>
          {/* Public Routes */}
          <Route path="/login" element={<PublicRoute><LoginPage /></PublicRoute>} />

          {/* Protected Routes inside MainLayout */}
          <Route path="/" element={<ProtectedRoute><MainLayout /></ProtectedRoute>}>
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<DashboardPage />} />

            {/* Registered Modules */}
            <Route path="pac" element={<PACPage />} />
            <Route path="requerimientos" element={<FSCPage />} />
            <Route path="compradores" element={<CompradoresPage />} />
            <Route path="contratos" element={<ContratosPage />} />
            <Route path="bodegas" element={<BodegasPage />} />
            <Route path="finanzas" element={<FinanzasPage />} />
            <Route path="cumplimiento" element={<CumplimientoPage />} />

            <Route path="*" element={<DashboardPage />} />
          </Route>
        </Routes>
      </div>
    </Router>
  );
}

export default App;
