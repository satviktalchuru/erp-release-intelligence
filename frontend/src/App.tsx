import { Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import { ToastProvider } from './components/Toast';
import Dashboard from './pages/Dashboard';
import Uploads from './pages/Uploads';
import PipelineRuns from './pages/PipelineRuns';
import Releases from './pages/Releases';
import Features from './pages/Features';
import QATasks from './pages/QATasks';
import Search from './pages/Search';
import DataQuality from './pages/DataQuality';
import Lineage from './pages/Lineage';
import System from './pages/System';

export default function App() {
  return (
    <ToastProvider>
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/uploads" element={<Uploads />} />
        <Route path="/pipeline-runs" element={<PipelineRuns />} />
        <Route path="/releases" element={<Releases />} />
        <Route path="/features" element={<Features />} />
        <Route path="/qa-tasks" element={<QATasks />} />
        <Route path="/search" element={<Search />} />
        <Route path="/data-quality" element={<DataQuality />} />
        <Route path="/lineage" element={<Lineage />} />
        <Route path="/system" element={<System />} />
      </Routes>
    </Layout>
    </ToastProvider>
  );
}
