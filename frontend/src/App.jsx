import React, { useState } from 'react';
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
  ArrowUpRight,
  Activity,
  AlertTriangle,
  Clock,
  Award
} from 'lucide-react';

export default function App() {
  const [currentView, setCurrentView] = useState('dashboard');
  const [showNotifications, setShowNotifications] = useState(false);

  // States للفلترة (فلتر واحد برك من كل catégorie)
  const [selectedYear, setSelectedYear] = useState(null);
  const [selectedStatus, setSelectedStatus] = useState(null);
  const [selectedCommittee, setSelectedCommittee] = useState(null);

  const [notifications, setNotifications] = useState([
    { id: 1, text: 'Amine Trabelsi is at risk – 73 days inactive', time: '10m ago', unread: true },
    { id: 2, text: 'Nour Khelifi joined the Outreach committee', time: '1h ago', unread: true },
    { id: 3, text: 'Sara Mansouri earned Media Star badge', time: '3h ago', unread: false },
    { id: 4, text: 'New monthly engagement report is ready', time: '1d ago', unread: false },
  ]);

  const allMembers = [
    { id: 1, name: 'Sara Mansouri', role: 'Software Engineering', year: '2nd', status: 'Active', committee: 'Media', score: 7.4, events: 12, lastActive: '20 Jul', badges: ['Media Star', 'Event Attendee'] },
    { id: 2, name: 'Nour Khelifi', role: 'Computer Science', year: '1st', status: 'Active', committee: 'Outreach', score: 6.8, events: 9, lastActive: '29 Jul', badges: ['Rising Star'] },
    { id: 3, name: 'Amine Trabelsi', role: 'Embedded Systems', year: '3rd', status: 'At-risk', committee: 'Research', score: 5.2, events: 7, lastActive: '10 May', badges: ['Research Fellow'] },
    { id: 4, name: 'Rania Chatti', role: 'Biomedical Engineering', year: 'Graduate', status: 'Inactive', committee: 'Events', score: 3.1, events: 5, lastActive: '10 Mar', badges: ['Alumni'] },
  ];

  // تصفية الأعضاء (فلتر واحد لكل نوع)
  const filteredMembers = allMembers.filter(member => {
    const matchYear = selectedYear ? member.year === selectedYear : true;
    const matchStatus = selectedStatus ? member.status.toLowerCase() === selectedStatus.toLowerCase() : true;
    const matchCommittee = selectedCommittee ? member.committee.toLowerCase() === selectedCommittee.toLowerCase() : true;
    return matchYear && matchStatus && matchCommittee;
  });

  const clearAllFilters = () => {
    setSelectedYear(null);
    setSelectedStatus(null);
    setSelectedCommittee(null);
  };

  const unreadCount = notifications.filter(n => n.unread).length;

  return (
    <div className="flex h-screen bg-slate-50 font-sans text-slate-800 overflow-hidden">
      
      {/* 1. SIDEBAR */}
      <aside className="w-64 bg-white border-r border-slate-200 flex flex-col justify-between hidden md:flex shrink-0">
        <div>
          <div className="flex items-center gap-3 px-6 py-5 border-b border-slate-100">
            <div className="bg-blue-600 text-white p-2 rounded-xl font-bold text-sm">MI</div>
            <div>
              <h1 className="font-bold text-slate-900 leading-tight text-sm">MemberInsight</h1>
              <span className="text-xs text-slate-400">IEEE ESSTHS</span>
            </div>
          </div>

          <div className="px-4 py-6">
            <p className="text-xs font-semibold text-slate-400 px-3 mb-3 uppercase tracking-wider">Main</p>
            <nav className="space-y-1">
              <button 
                onClick={() => setCurrentView('dashboard')}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'dashboard' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
              >
                <LayoutDashboard size={18} /> Dashboard
              </button>
              <button 
                onClick={() => setCurrentView('members')}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl font-medium text-sm transition-colors ${currentView === 'members' ? 'bg-blue-50 text-blue-600' : 'text-slate-600 hover:bg-slate-50'}`}
              >
                <Users size={18} /> Members
              </button>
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

        <div className="p-4 border-t border-slate-100 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold text-sm">OA</div>
            <div>
              <p className="text-sm font-bold text-slate-900 leading-tight">Omar Aziz</p>
              <p className="text-xs text-slate-400">IEEE Officer</p>
            </div>
          </div>
        </div>
      </aside>

      {/* 2. MAIN CONTENT AREA */}
      <main className="flex-1 flex flex-col h-screen overflow-y-auto">
        
        {/* Topbar */}
        <header className="bg-white border-b border-slate-200 px-8 py-4 flex items-center justify-between sticky top-0 z-20">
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
          
          <div className="flex items-center gap-4 relative">
            <div className="relative">
              <button 
                onClick={() => setShowNotifications(!showNotifications)}
                className="p-2 text-slate-600 hover:bg-slate-100 rounded-xl relative transition-colors"
              >
                <Bell size={20} />
                {unreadCount > 0 && (
                  <span className="absolute top-1.5 right-1.5 w-2.5 h-2.5 bg-red-500 rounded-full ring-2 ring-white"></span>
                )}
              </button>

              {showNotifications && (
                <div className="absolute right-0 mt-3 w-80 bg-white border border-slate-200 rounded-2xl shadow-xl py-3 px-4 z-50">
                  <div className="flex items-center justify-between pb-3 border-b border-slate-100 mb-3">
                    <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">Notifications</h3>
                    <button 
                      onClick={() => setNotifications(notifications.map(n => ({ ...n, unread: false })))}
                      className="text-xs text-blue-600 font-semibold hover:underline"
                    >
                      Mark all as read
                    </button>
                  </div>
                  <div className="space-y-3 max-h-64 overflow-y-auto">
                    {notifications.map((notif) => (
                      <div key={notif.id} className={`p-2.5 rounded-xl text-xs transition-colors flex gap-2 items-start ${notif.unread ? 'bg-blue-50/50' : 'hover:bg-slate-50'}`}>
                        {notif.unread ? <span className="w-2 h-2 mt-1 bg-blue-600 rounded-full shrink-0"></span> : <span className="w-2 h-2 mt-1 opacity-0 shrink-0"></span>}
                        <div className="flex-1">
                          <p className="text-slate-800 font-medium leading-relaxed">{notif.text}</p>
                          <span className="text-[10px] text-slate-400 mt-1 block flex items-center gap-1"><Clock size={10} /> {notif.time}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="flex items-center gap-2 border-l pl-4 border-slate-200">
              <div className="w-8 h-8 bg-blue-600 text-white rounded-full flex items-center justify-center font-bold text-xs">OA</div>
              <span className="text-sm font-semibold text-slate-700">Omar Aziz</span>
            </div>
          </div>
        </header>

        {/* Dynamic Body Content */}
        {currentView === 'dashboard' ? (
          
          /* DASHBOARD VIEW (مع الأجزاء الكل القديمة المتكاملة) */
          <div className="p-8 space-y-6">
            <div className="flex justify-between items-center">
              <div>
                <h2 className="text-2xl font-bold text-slate-900">Dashboard</h2>
                <p className="text-xs text-slate-400">Aug 5, 2026</p>
              </div>
            </div>

            {/* Top 4 Stats Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="flex justify-between items-start mb-4">
                  <div className="p-2.5 bg-blue-50 text-blue-600 rounded-xl"><Users size={20} /></div>
                  <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-1 rounded-lg flex items-center gap-1">+5.8% <ArrowUpRight size={12} /></span>
                </div>
                <h3 className="text-3xl font-bold text-slate-900">108</h3>
                <p className="text-xs text-slate-400 mt-1">Total Members</p>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="flex justify-between items-start mb-4">
                  <div className="p-2.5 bg-emerald-50 text-emerald-600 rounded-xl"><Activity size={20} /></div>
                  <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-1 rounded-lg flex items-center gap-1">+13.2% <ArrowUpRight size={12} /></span>
                </div>
                <h3 className="text-3xl font-bold text-slate-900">100</h3>
                <p className="text-xs text-slate-400 mt-1">Active Members</p>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="flex justify-between items-start mb-4">
                  <div className="p-2.5 bg-indigo-50 text-indigo-600 rounded-xl"><TrendingUp size={20} /></div>
                  <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2 py-1 rounded-lg flex items-center gap-1">+0.4 <ArrowUpRight size={12} /></span>
                </div>
                <h3 className="text-3xl font-bold text-slate-900">7.0</h3>
                <p className="text-xs text-slate-400 mt-1">Avg Engagement</p>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm">
                <div className="flex justify-between items-start mb-4">
                  <div className="p-2.5 bg-red-50 text-red-600 rounded-xl"><AlertTriangle size={20} /></div>
                  <span className="text-xs font-bold text-red-600 bg-red-50 px-2 py-1 rounded-lg">-2</span>
                </div>
                <h3 className="text-3xl font-bold text-slate-900">14</h3>
                <p className="text-xs text-slate-400 mt-1">At-Risk Members</p>
              </div>
            </div>

            {/* Middle Section: Member Growth & Engagement */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                <div className="flex justify-between items-center">
                  <div>
                    <h3 className="font-bold text-slate-900 text-sm">Member Growth</h3>
                    <p className="text-xs text-slate-400">Past 14 months</p>
                  </div>
                  <span className="text-xs font-bold text-blue-600 bg-blue-50 px-2.5 py-1 rounded-lg">+38.8%</span>
                </div>
                <div className="h-48 flex items-end justify-between pt-6 border-b border-slate-100 px-2">
                  {/* Simple visual representation for growth line chart */}
                  <div className="w-full h-full flex items-end">
                    <svg className="w-full h-full overflow-visible" viewBox="0 0 500 150">
                      <path d="M 0 120 Q 125 100 250 80 T 500 20" fill="none" stroke="#2563eb" strokeWidth="3" />
                    </svg>
                  </div>
                </div>
              </div>

              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                <h3 className="font-bold text-slate-900 text-sm">Engagement</h3>
                <p className="text-xs text-slate-400">Score distribution</p>
                <div className="flex items-center justify-center py-4">
                  <div className="w-32 h-32 rounded-full border-8 border-blue-600 border-t-emerald-500 border-r-amber-500 border-b-red-500 flex items-center justify-center">
                    <span className="text-xs font-bold text-slate-600">Distribution</span>
                  </div>
                </div>
                <div className="space-y-1.5 text-xs">
                  <div className="flex justify-between items-center text-slate-600"><span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-emerald-500"></span> Excellent (8-10)</span> <span className="font-semibold">22%</span></div>
                  <div className="flex justify-between items-center text-slate-600"><span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-blue-600"></span> Good (6-8)</span> <span className="font-semibold">38%</span></div>
                  <div className="flex justify-between items-center text-slate-600"><span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-amber-500"></span> Average (4-6)</span> <span className="font-semibold">28%</span></div>
                  <div className="flex justify-between items-center text-slate-600"><span className="flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-red-500"></span> At Risk (&lt;4)</span> <span className="font-semibold">12%</span></div>
                </div>
              </div>
            </div>

            {/* Bottom Section: Recent Activity & AI Insights / Top Contributors */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-2 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                <div className="flex justify-between items-center">
                  <h3 className="font-bold text-slate-900 text-sm">Recent Activity</h3>
                  <a href="#" className="text-xs text-blue-600 font-semibold hover:underline">View all &gt;</a>
                </div>
                <div className="space-y-3 text-xs">
                  <div className="flex items-center justify-between p-2.5 rounded-xl hover:bg-slate-50 transition-colors">
                    <span className="flex items-center gap-2 font-medium text-slate-700"><span className="w-2 h-2 rounded-full bg-emerald-500"></span> Lina Bouaziz Earned AWS Certification</span>
                    <span className="text-slate-400">2 hours ago</span>
                  </div>
                  <div className="flex items-center justify-between p-2.5 rounded-xl hover:bg-slate-50 transition-colors">
                    <span className="flex items-center gap-2 font-medium text-slate-700"><span className="w-2 h-2 rounded-full bg-blue-600"></span> Tarek Mejri Attended Docker Workshop</span>
                    <span className="text-slate-400">5 hours ago</span>
                  </div>
                  <div className="flex items-center justify-between p-2.5 rounded-xl hover:bg-slate-50 transition-colors">
                    <span className="flex items-center gap-2 font-medium text-slate-700"><span className="w-2 h-2 rounded-full bg-amber-500"></span> Nour Khelifi Volunteered at Science Fair</span>
                    <span className="text-slate-400">1 day ago</span>
                  </div>
                  <div className="flex items-center justify-between p-2.5 rounded-xl hover:bg-slate-50 transition-colors">
                    <span className="flex items-center gap-2 font-medium text-slate-700"><span className="w-2 h-2 rounded-full bg-blue-600"></span> Khalil Ben Ali Organized TechMeet Tunis 2026</span>
                    <span className="text-slate-400">2 days ago</span>
                  </div>
                </div>
              </div>

              <div className="space-y-6">
                <div className="bg-blue-600 text-white p-6 rounded-2xl shadow-sm space-y-3">
                  <div className="flex justify-between items-center">
                    <h3 className="font-bold text-sm flex items-center gap-2"><Lightbulb size={16} /> AI Insights</h3>
                    <span className="text-[10px] bg-blue-500 px-2 py-0.5 rounded-full font-semibold">Live</span>
                  </div>
                  <ul className="space-y-2 text-xs text-blue-100">
                    <li>• Participation dropped 12% in Embedded Systems vs last quarter.</li>
                    <li>• Software committee leads with 8.4 avg score this month.</li>
                    <li>• First-year students show strong onboarding engagement.</li>
                  </ul>
                  <a href="#" className="text-xs text-white font-semibold underline block pt-1">View all insights &gt;</a>
                </div>

                <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                  <div className="flex justify-between items-center">
                    <h3 className="font-bold text-slate-900 text-sm">Top Contributors</h3>
                    <Award size={16} className="text-amber-500" />
                  </div>
                  <div className="space-y-3 text-xs">
                    <div className="flex justify-between items-center">
                      <span className="font-medium text-slate-700">1. Lina Bouaziz <span className="block text-[10px] text-slate-400">CS</span></span>
                      <span className="font-bold text-blue-600">9.2</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="font-medium text-slate-700">2. Youssef Hammami <span className="block text-[10px] text-slate-400">EE</span></span>
                      <span className="font-bold text-blue-600">8.6</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="font-medium text-slate-700">3. Khalil Ben Ali <span className="block text-[10px] text-slate-400">ME</span></span>
                      <span className="font-bold text-blue-600">8.1</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

        ) : (

          /* MEMBERS EXPLORER VIEW (مع الفلترة المضبوطة) */
          <div className="flex flex-1 overflow-hidden">
            
            {/* Filters Sidebar */}
            <div className="w-64 bg-white border-r border-slate-200 p-6 overflow-y-auto space-y-6">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-slate-900 text-sm">Filters</h3>
                {(selectedYear || selectedStatus || selectedCommittee) && (
                  <button onClick={clearAllFilters} className="text-xs text-blue-600 hover:underline font-semibold">Clear</button>
                )}
              </div>

              {/* YEAR FILTER */}
              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Year</p>
                <div className="space-y-1 text-sm">
                  {['1st', '2nd', '3rd', '4th', 'Graduate'].map((yr) => (
                    <button
                      key={yr}
                      onClick={() => setSelectedYear(selectedYear === yr ? null : yr)}
                      className={`w-full text-left px-3 py-1.5 rounded-xl font-medium transition-colors ${selectedYear === yr ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
                    >
                      {yr}
                    </button>
                  ))}
                </div>
              </div>

              {/* STATUS FILTER */}
              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Status</p>
                <div className="space-y-1 text-sm">
                  {['Active', 'At-risk', 'Inactive'].map((st) => (
                    <button
                      key={st}
                      onClick={() => setSelectedStatus(selectedStatus === st ? null : st)}
                      className={`w-full text-left px-3 py-1.5 rounded-xl font-medium transition-colors ${selectedStatus === st ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
                    >
                      {st}
                    </button>
                  ))}
                </div>
              </div>

              {/* COMMITTEE FILTER */}
              <div>
                <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">Committee</p>
                <div className="space-y-1 text-sm">
                  {['Software', 'Hardware', 'Media', 'Outreach', 'Events', 'Research'].map((com) => (
                    <button
                      key={com}
                      onClick={() => setSelectedCommittee(selectedCommittee === com ? null : com)}
                      className={`w-full text-left px-3 py-1.5 rounded-xl font-medium transition-colors ${selectedCommittee === com ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-50'}`}
                    >
                      {com}
                    </button>
                  ))}
                </div>
              </div>
            </div>

            {/* Members Main Area */}
            <div className="flex-1 p-8 overflow-y-auto bg-slate-50 space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-xl font-bold text-slate-900">Members Explorer</h2>
                  <p className="text-xs text-slate-400">Aug 5, 2026</p>
                </div>
                <span className="text-xs bg-slate-200 text-slate-700 font-bold px-3 py-1 rounded-full">{filteredMembers.length} members</span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {filteredMembers.length > 0 ? (
                  filteredMembers.map((member) => (
                    <div key={member.id} className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
                      <div className="flex items-start justify-between">
                        <div className="flex items-center gap-3">
                          <div className="w-12 h-12 bg-blue-600 text-white rounded-2xl flex items-center justify-center font-bold">
                            {member.name.split(' ').map(n => n[0]).join('')}
                          </div>
                          <div>
                            <h4 className="font-bold text-slate-900">{member.name}</h4>
                            <p className="text-xs text-slate-400">{member.role} · {member.year} year</p>
                          </div>
                        </div>
                        <div className="text-right">
                          <span className="text-xl font-bold text-blue-600">{member.score}</span>
                          <p className="text-[10px] text-slate-400 uppercase">score</p>
                        </div>
                      </div>
                      <div className="flex gap-2">
                        {member.badges.map((badge, idx) => (
                          <span key={idx} className="text-xs bg-blue-50 text-blue-600 font-semibold px-2.5 py-1 rounded-lg">{badge}</span>
                        ))}
                      </div>
                      <div className="flex items-center justify-between pt-4 border-t border-slate-100 text-xs text-slate-500">
                        <span>{member.events} Events</span>
                        <span>Last active: {member.lastActive}</span>
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="col-span-2 text-center py-12 text-slate-400 text-sm">
                    No members found matching the selected filters.
                  </div>
                )}
              </div>
            </div>

          </div>
        )}

      </main>

    </div>
  );
}