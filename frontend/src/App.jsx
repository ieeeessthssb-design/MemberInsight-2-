import React from 'react';
import { 
  LayoutDashboard, 
  Users, 
  TrendingUp, 
  Lightbulb, 
  FileText, 
  Settings, 
  HelpCircle, 
  Bell, 
  Search, 
  ShieldAlert, 
  UserCheck, 
  Award,
  ArrowUpRight
} from 'lucide-react';

export default function App() {
  return (
    <div className="flex h-screen bg-slate-50 font-sans text-slate-800 overflow-hidden">
      
      {/* 1. SIDEBAR */}
      <aside className="w-64 bg-white border-r border-slate-200 flex flex-col justify-between hidden md:flex">
        <div>
          {/* Logo Area */}
          <div className="flex items-center gap-3 px-6 py-5 border-b border-slate-100">
            <div className="bg-blue-600 text-white p-2 rounded-xl font-bold text-sm">MI</div>
            <div>
              <h1 className="font-bold text-slate-900 leading-tight text-sm">MemberInsight</h1>
              <span className="text-xs text-slate-400">IEEE ENISO</span>
            </div>
          </div>

          {/* Nav Links */}
          <div className="px-4 py-6">
            <p className="text-xs font-semibold text-slate-400 px-3 mb-3 uppercase tracking-wider">Main</p>
            <nav className="space-y-1">
              <a href="#" className="flex items-center gap-3 px-3 py-2.5 rounded-xl bg-blue-50 text-blue-600 font-medium text-sm">
                <LayoutDashboard size={18} /> Dashboard
              </a>
              <a href="#" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-slate-600 hover:bg-slate-50 font-medium text-sm">
                <Users size={18} /> Members
              </a>
              <a href="#" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-slate-600 hover:bg-slate-50 font-medium text-sm">
                <TrendingUp size={18} /> Engagement
              </a>
              <a href="#" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-slate-600 hover:bg-slate-50 font-medium text-sm">
                <Lightbulb size={18} /> Insights
              </a>
              <a href="#" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-slate-600 hover:bg-slate-50 font-medium text-sm">
                <FileText size={18} /> Reports
              </a>
            </nav>

            <p className="text-xs font-semibold text-slate-400 px-3 mt-8 mb-3 uppercase tracking-wider">System</p>
            <nav className="space-y-1">
              <a href="#" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-slate-600 hover:bg-slate-50 font-medium text-sm">
                <Settings size={18} /> Settings
              </a>
              <a href="#" className="flex items-center gap-3 px-3 py-2.5 rounded-xl text-slate-600 hover:bg-slate-50 font-medium text-sm">
                <HelpCircle size={18} /> Help & Support
              </a>
            </nav>
          </div>
        </div>

        {/* User Profile Footer */}
        <div className="p-4 border-t border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold text-sm">OA</div>
            <div>
              <p className="text-sm font-bold text-slate-900 leading-tight">Omar Aziz</p>
              <p className="text-xs text-slate-400">EECC Officer</p>
            </div>
          </div>
        </div>
      </aside>

      {/* 2. MAIN CONTENT AREA */}
      <main className="flex-1 flex flex-col h-screen overflow-y-auto">
        
        {/* Topbar */}
        <header className="bg-white border-b border-slate-200 px-8 py-4 flex items-center justify-between sticky top-0 z-10">
          <div className="flex items-center gap-4 w-1/3">
            <div className="relative w-full">
              <Search className="absolute left-3 top-2.5 text-slate-400" size={18} />
              <input 
                type="text" 
                placeholder="Search members..." 
                className="w-full bg-slate-100 pl-10 pr-4 py-2 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-blue-500/20"
              />
            </div>
          </div>
          <div className="flex items-center gap-4">
            <button className="p-2 text-slate-600 hover:bg-slate-100 rounded-xl relative">
              <Bell size={20} />
              <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-red-500 rounded-full"></span>
            </button>
            <div className="flex items-center gap-2 border-l pl-4 border-slate-200">
              <div className="w-8 h-8 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold text-xs">OA</div>
              <span className="text-sm font-semibold text-slate-700">Omar Aziz</span>
            </div>
          </div>
        </header>

        {/* Dashboard Body */}
        <div className="p-8 space-y-6">
          <div className="flex justify-between items-center">
            <div>
              <h2 className="text-2xl font-bold text-slate-900">Dashboard</h2>
              <p className="text-xs text-slate-400">Overview & statistics</p>
            </div>
          </div>

          {/* Stats Cards Row */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            
            {/* Card 1 */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
              <div className="flex justify-between items-start mb-4">
                <div className="p-2.5 bg-blue-50 text-blue-600 rounded-xl"><Users size={20} /></div>
                <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-1 rounded-lg flex items-center gap-1">+5.8% <ArrowUpRight size={12} /></span>
              </div>
              <h3 className="text-3xl font-bold text-slate-900">108</h3>
              <p className="text-xs text-slate-400 mt-1">Total Members</p>
            </div>

            {/* Card 2 */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
              <div className="flex justify-between items-start mb-4">
                <div className="p-2.5 bg-emerald-50 text-emerald-600 rounded-xl"><UserCheck size={20} /></div>
                <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-1 rounded-lg flex items-center gap-1">+12.3% <ArrowUpRight size={12} /></span>
              </div>
              <h3 className="text-3xl font-bold text-slate-900">100</h3>
              <p className="text-xs text-slate-400 mt-1">Active Members</p>
            </div>

            {/* Card 3 */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
              <div className="flex justify-between items-start mb-4">
                <div className="p-2.5 bg-indigo-50 text-indigo-600 rounded-xl"><Award size={20} /></div>
                <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-1 rounded-lg">+0.4</span>
              </div>
              <h3 className="text-3xl font-bold text-slate-900">7.0</h3>
              <p className="text-xs text-slate-400 mt-1">Avg Engagement</p>
            </div>

            {/* Card 4 */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
              <div className="flex justify-between items-start mb-4">
                <div className="p-2.5 bg-red-50 text-red-600 rounded-xl"><ShieldAlert size={20} /></div>
                <span className="text-xs font-bold text-red-600 bg-red-50 px-2 py-1 rounded-lg">Alert</span>
              </div>
              <h3 className="text-3xl font-bold text-slate-900">14</h3>
              <p className="text-xs text-slate-400 mt-1">At Risk Members</p>
            </div>

          </div>

          {/* Bottom Section */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            
            {/* Recent Activity */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm lg:col-span-2">
              <div className="flex justify-between items-center mb-4">
                <h4 className="font-bold text-slate-900">Recent Activity</h4>
                <a href="#" className="text-xs font-semibold text-blue-600 hover:underline">View all</a>
              </div>
              <div className="space-y-4">
                <div className="flex items-center justify-between pb-3 border-b border-slate-100 text-sm">
                  <div className="flex items-center gap-3">
                    <span className="w-2 h-2 bg-emerald-500 rounded-full"></span>
                    <p className="text-slate-700"><strong className="text-slate-900">Lina Bouaziz</strong> earned Web Certification</p>
                  </div>
                  <span className="text-xs text-slate-400">2 hours ago</span>
                </div>
                <div className="flex items-center justify-between pb-3 border-b border-slate-100 text-sm">
                  <div className="flex items-center gap-3">
                    <span className="w-2 h-2 bg-blue-500 rounded-full"></span>
                    <p className="text-slate-700"><strong className="text-slate-900">Tarak Majri</strong> attended Docker Workshop</p>
                  </div>
                  <span className="text-xs text-slate-400">5 hours ago</span>
                </div>
                <div className="flex items-center justify-between pb-3 border-b border-slate-100 text-sm">
                  <div className="flex items-center gap-3">
                    <span className="w-2 h-2 bg-amber-500 rounded-full"></span>
                    <p className="text-slate-700"><strong className="text-slate-900">Nour Khelifi</strong> volunteered at Science Fair</p>
                  </div>
                  <span className="text-xs text-slate-400">1 day ago</span>
                </div>
              </div>
            </div>

            {/* Top Contributors */}
            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
              <h4 className="font-bold text-slate-900 mb-4">Top Contributors</h4>
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-bold text-amber-600 bg-amber-50 w-6 h-6 rounded-full flex items-center justify-center">1</span>
                    <div>
                      <p className="text-sm font-bold text-slate-900 leading-tight">Lina Bouaziz</p>
                      <p className="text-xs text-slate-400">CS</p>
                    </div>
                  </div>
                  <span className="text-sm font-bold text-blue-600">9.2</span>
                </div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-bold text-slate-500 bg-slate-100 w-6 h-6 rounded-full flex items-center justify-center">2</span>
                    <div>
                      <p className="text-sm font-bold text-slate-900 leading-tight">Youssef Hammami</p>
                      <p className="text-xs text-slate-400">EE</p>
                    </div>
                  </div>
                  <span className="text-sm font-bold text-blue-600">8.8</span>
                </div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <span className="text-xs font-bold text-amber-700 bg-amber-100/50 w-6 h-6 rounded-full flex items-center justify-center">3</span>
                    <div>
                      <p className="text-sm font-bold text-slate-900 leading-tight">Khalil Ben Ali</p>
                      <p className="text-xs text-slate-400">ME</p>
                    </div>
                  </div>
                  <span className="text-sm font-bold text-blue-600">8.1</span>
                </div>
              </div>
            </div>

          </div>

        </div>

      </main>

    </div>
  );
}