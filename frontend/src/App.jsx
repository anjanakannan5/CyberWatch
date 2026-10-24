import React, { useState } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import Navbar from './components/Navbar';
import AboutModal from './components/AboutModal';

import Overview from './pages/Overview';
import LiveTraffic from './pages/LiveTraffic';
import Investigations from './pages/Investigations';
import Analytics from './pages/Analytics';
import Infrastructure from './pages/Infrastructure';
import ProjectInfo from './pages/ProjectInfo';

export default function App() {
  const [isAboutOpen, setIsAboutOpen] = useState(false);

  return (
    <div className="app-container">
      {/* Full-width Top Navigation Shell */}
      <Navbar onOpenAbout={() => setIsAboutOpen(true)} />

      {/* Main Content Area */}
      <main className="main-content">
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/live" element={<LiveTraffic />} />
          <Route path="/investigations" element={<Investigations />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/infrastructure" element={<Infrastructure />} />
          <Route path="/about" element={<ProjectInfo />} />

          {/* Backward compatibility redirects */}
          <Route path="/threats" element={<Navigate to="/investigations" replace />} />
          <Route path="/events" element={<Navigate to="/investigations" replace />} />
          <Route path="/reports" element={<Navigate to="/analytics" replace />} />
          <Route path="/ml" element={<Navigate to="/analytics" replace />} />
          <Route path="/status" element={<Navigate to="/infrastructure" replace />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>

      {/* Academic Specifications Modal */}
      <AboutModal isOpen={isAboutOpen} onClose={() => setIsAboutOpen(false)} />
    </div>
  );
}
