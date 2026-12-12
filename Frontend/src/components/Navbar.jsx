import React, { useState, useEffect } from 'react';
import { Icon } from '@iconify/react';
import { Link } from 'react-router-dom';
import { getMe, setSession, AUTH_EVENT } from '../services/api';
import PhoneLoginModal from './PhoneLoginModal';
import MyReportsModal from './MyReportsModal';

const Navbar = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [user, setUser] = useState(null);
  const [showReports, setShowReports] = useState(false);

  useEffect(() => {
    const loadUser = () => {
      if (!localStorage.getItem('token')) {
        setUser(null);
        return;
      }
      getMe().then(setUser).catch(() => {
        localStorage.removeItem('token');
        setUser(null);
      });
    };
    loadUser();
    // Login/logout from anywhere (e.g. the checkout on the Pricing section).
    const onAuthChanged = (e) => (e.detail?.user ? setUser(e.detail.user) : loadUser());
    window.addEventListener(AUTH_EVENT, onAuthChanged);
    return () => window.removeEventListener(AUTH_EVENT, onAuthChanged);
  }, []);

  const handleLogout = () => {
    setSession(null);
    setUser(null);
  };

  const openAuthModal = () => setShowAuthModal(true);

  const displayName = user?.name || (user?.contactNo ? `+${(user.countryCode || '+91').replace('+', '')} ${user.contactNo}` : user?.email || 'User');

  const menuItems = [
    { label: 'Panchang', icon: 'ph:sun-fill', href: null, route: '/panchang/today' },
    { label: 'Muhurat', icon: 'ph:hourglass-medium-fill', href: null, route: '/panchang/muhurat' },
    { label: 'Day guide', icon: 'ph:calendar-check-fill', href: null, route: '/panchang/day-guide' },
    { label: 'Puja', icon: 'ph:flower-lotus-fill', href: '/#astro-hub', route: null },
    { label: 'Reports', icon: 'ph:file-text-fill', href: '/#pricing', route: null },
    { label: 'Horoscope', icon: 'ph:moon-stars-fill', href: '/#features', route: null },
    { label: 'Shop', icon: 'ph:shopping-bag-fill', href: '/#astro-hub', route: null },
    { label: 'Blog', icon: 'ph:feather-fill', href: '/#footer', route: null },
  ];

  return (
    <>
      <nav className="fixed top-0 left-0 w-full z-[999] px-4 md:px-8 py-3 bg-white/90 backdrop-blur-md border-b border-amber-100/50 shadow-sm transition-all duration-300">
        <div className="max-w-7xl mx-auto flex justify-between items-center gap-4">
          <Link to="/" className="font-serif font-black text-2xl text-slate-900 tracking-tight flex items-center gap-2 no-underline group shrink-0">
            <span className="w-9 h-9 rounded-full bg-gradient-to-br from-amber-500 to-amber-700 text-white grid place-items-center shadow-md shadow-amber-500/30">
              <Icon icon="ph:sparkle-fill" className="text-lg" />
            </span>
            <span>AstroTech<span className="text-transparent bg-clip-text bg-gradient-to-r from-amber-500 to-amber-700">Wealth</span></span>
          </Link>

          {/* Desktop Links */}
          <div className="hidden lg:flex items-center gap-1 bg-white/70 px-3 py-1.5 rounded-full border border-amber-100 shadow-sm backdrop-blur-sm flex-1 justify-center">
            {menuItems.map((item) => (
              item.route ? (
                <Link
                  key={item.label}
                  to={item.route}
                  className="text-sm font-semibold text-slate-700 hover:text-amber-700 transition-colors px-2.5 py-1.5 rounded-full hover:bg-amber-50 flex items-center gap-1.5 no-underline whitespace-nowrap"
                >
                  <Icon icon={item.icon} className="text-amber-600 text-base" />
                  {item.label}
                </Link>
              ) : (
                <a
                  key={item.label}
                  href={item.href}
                  className="text-sm font-semibold text-slate-700 hover:text-amber-700 transition-colors px-2.5 py-1.5 rounded-full hover:bg-amber-50 flex items-center gap-1.5 no-underline whitespace-nowrap"
                >
                  <Icon icon={item.icon} className="text-amber-600 text-base" />
                  {item.label}
                </a>
              )
            ))}
          </div>

          <div className="hidden lg:flex items-center gap-3 shrink-0">
            <select className="border border-slate-200 bg-white rounded-lg px-3 py-1.5 text-sm font-medium text-slate-600 focus:outline-none focus:ring-2 focus:ring-amber-500">
              <option>English</option>
              <option>Hindi</option>
            </select>

            {user ? (
              <div className="flex items-center gap-2">
                <div className="flex items-center gap-2 pl-2 pr-4 py-1.5 rounded-full bg-slate-50 border border-slate-100">
                  <div className="w-8 h-8 rounded-full bg-gradient-to-br from-amber-400 to-amber-600 flex items-center justify-center text-white text-xs font-bold shadow-sm">
                    {user.name ? user.name.charAt(0).toUpperCase() : <Icon icon="ph:user-bold" />}
                  </div>
                  <span className="text-xs font-bold text-slate-700">{user.name ? user.name.split(' ')[0] : displayName}</span>
                </div>
                <button onClick={() => setShowReports(true)} className="w-8 h-8 rounded-full flex items-center justify-center text-slate-400 hover:text-amber-600 hover:bg-amber-50 transition-all" title="My reports">
                  <Icon icon="ph:file-text-bold" />
                </button>
                <button onClick={handleLogout} className="w-8 h-8 rounded-full flex items-center justify-center text-slate-400 hover:text-red-500 hover:bg-red-50 transition-all" title="Logout">
                  <Icon icon="ph:sign-out-bold" />
                </button>
              </div>
            ) : (
              <button
                onClick={openAuthModal}
                className="bg-gradient-to-r from-amber-500 to-amber-600 text-white px-6 py-2 rounded-full font-bold text-sm hover:opacity-90 transition-all shadow-lg shadow-amber-300/50 flex items-center gap-2"
              >
                <Icon icon="ph:user-circle-fill" className="text-base" />
                Sign In
              </button>
            )}
          </div>

          {/* Mobile Menu Button */}
          <button className="md:hidden text-2xl text-slate-800 p-2" onClick={() => setIsOpen(!isOpen)}>
            <Icon icon={isOpen ? "ph:x-bold" : "ph:list-bold"} />
          </button>
        </div>

        {/* Mobile Menu Content */}
        {isOpen && (
          <div className="lg:hidden absolute top-full left-0 w-full bg-white border-b border-slate-100 p-6 flex flex-col gap-4 shadow-xl animate-fadeIn h-screen z-[998] overflow-y-auto">
            <Link to="/" onClick={() => setIsOpen(false)} className="flex items-center p-3 rounded-xl bg-slate-50 hover:bg-amber-50 text-slate-600 hover:text-amber-700 font-bold transition-all">
              <Icon icon="ph:house-bold" className="mr-3 text-lg" />
              Home
            </Link>

            {menuItems.map((item) => (
              item.route ? (
                <Link
                  key={item.label}
                  to={item.route}
                  onClick={() => setIsOpen(false)}
                  className="flex items-center p-3 rounded-xl bg-slate-50 hover:bg-amber-50 text-slate-600 hover:text-amber-700 font-bold transition-all"
                >
                  <Icon icon={item.icon} className="mr-3 text-lg" />
                  {item.label}
                </Link>
              ) : (
                <a
                  key={item.label}
                  href={item.href}
                  onClick={() => setIsOpen(false)}
                  className="flex items-center p-3 rounded-xl bg-slate-50 hover:bg-amber-50 text-slate-600 hover:text-amber-700 font-bold transition-all"
                >
                  <Icon icon={item.icon} className="mr-3 text-lg" />
                  {item.label}
                </a>
              )
            ))}

            <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
              <label className="block text-xs font-bold uppercase tracking-widest text-slate-500 mb-1">Language</label>
              <select className="w-full border border-slate-200 bg-white rounded-lg px-3 py-2 text-sm font-medium text-slate-600 focus:outline-none focus:ring-2 focus:ring-amber-500">
                <option>English</option>
                <option>Hindi</option>
              </select>
            </div>

            <div className="h-px bg-slate-100 my-2"></div>

            {user && (
              <button onClick={() => { setShowReports(true); setIsOpen(false); }} className="flex items-center justify-center p-3 text-amber-700 font-bold bg-amber-50 rounded-xl">
                <Icon icon="ph:file-text-bold" className="mr-2 text-lg" />
                My reports
              </button>
            )}
            {user ? (
              <button onClick={() => { handleLogout(); setIsOpen(false); }} className="flex items-center justify-center p-3 text-red-500 font-bold bg-red-50 rounded-xl">
                Logout
              </button>
            ) : (
              <button onClick={() => { openAuthModal(); setIsOpen(false); }} className="p-3 text-white font-bold bg-amber-600 rounded-xl hover:bg-amber-700 shadow-lg shadow-amber-200">
                Sign In with Mobile
              </button>
            )}
          </div>
        )}
      </nav>

      {/* Auth Modal: phone OTP, same account as the mobile app */}
      <PhoneLoginModal
        open={showAuthModal}
        onClose={() => setShowAuthModal(false)}
        onSuccess={setUser}
      />
      <MyReportsModal open={showReports && !!user} onClose={() => setShowReports(false)} />

      {/* CSS for animations */}
      <style>{`
        @keyframes fadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        @keyframes slideUp {
          from { opacity: 0; transform: translateY(20px); }
          to { opacity: 1; transform: translateY(0); }
        }
        .animate-fadeIn {
          animation: fadeIn 0.2s ease-out;
        }
        .animate-slideUp {
          animation: slideUp 0.3s ease-out;
        }
      `}</style>
    </>
  );
};
export default Navbar;
