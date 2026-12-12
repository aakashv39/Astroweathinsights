import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useSearchParams } from 'react-router-dom';
import Navbar from './components/Navbar';
import Hero from './components/Hero';
import Features from './components/Features';
import Pricing from './components/Pricing';
import Footer from './components/Footer';
import LiveStatsStrip from './components/LiveStatsStrip';
import AstroHub from './components/AstroHub';
import HowItWorks from './components/HowItWorks';

import ConsultationForm from './components/ConsultationForm';
import BookConsultancy from './components/BookConsultancy';
import Chatbot from './components/Chatbot';
import TradingInsights from './components/TradingInsights';
import AstroLab from './components/AstroLab';
// New Panchang & Muhurat pages (not linked from the menu yet).
import TodayPanchang from './components/panchang/TodayPanchang';
import MuhuratFinder from './components/panchang/MuhuratFinder';
import DayGuide from './components/panchang/DayGuide';

// Old /panchang links (and its ?tab=muhurat) open the new Panchang pages.
function PanchangRedirect() {
  const [params] = useSearchParams();
  const to = params.get('tab') === 'muhurat' ? '/panchang/muhurat' : '/panchang/today';
  return <Navigate to={to} replace />;
}

function App() {
  return (
    <Router>
      <div className="overflow-x-hidden min-h-screen">
        <Navbar />
        <Routes>
          <Route path="/" element={
            <>
              <Hero />
              <LiveStatsStrip />
              <AstroHub />
              <Features />
              <HowItWorks />
              <Pricing />
            </>
          } />
          <Route path="/get-started" element={<ConsultationForm />} />
          <Route path="/book-consultancy" element={<BookConsultancy />} />
          <Route path="/panchang" element={<PanchangRedirect />} />
          <Route path="/panchang/today" element={<TodayPanchang />} />
          <Route path="/panchang/muhurat" element={<MuhuratFinder />} />
          <Route path="/panchang/day-guide" element={<DayGuide />} />
          <Route path="/trading-insights" element={<TradingInsights />} />
          <Route path="/astro-lab" element={<AstroLab />} />
        </Routes>
        <Footer />
        <Chatbot />
      </div>
    </Router>
  );
}

export default App;
