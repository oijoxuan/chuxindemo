import { useState } from 'react';
import { Menu, X, Camera, BarChart3, Settings, FileText } from 'lucide-react';
import { motion, AnimatePresence } from 'motion/react';
import { DetectionPage } from './components/DetectionPage';

type MenuItem = {
  id: string;
  label: string;
  icon: React.ElementType;
  component?: React.ReactNode;
};

export default function App() {
  const [selectedMenu, setSelectedMenu] = useState('detection');
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);

  const menuItems: MenuItem[] = [
    {
      id: 'detection',
      label: '出餐口实时检测',
      icon: Camera,
      component: <DetectionPage />
    },
    {
      id: 'statistics',
      label: '数据统计分析',
      icon: BarChart3,
    },
    {
      id: 'reports',
      label: '检测报告',
      icon: FileText,
    },
    {
      id: 'settings',
      label: '系统设置',
      icon: Settings,
    }
  ];

  const activeMenuItem = menuItems.find(item => item.id === selectedMenu);

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* 顶部导航栏 */}
      <header className="bg-white shadow-sm border-b border-gray-200 sticky top-0 z-50">
        <div className="px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-lg flex items-center justify-center">
              <Camera className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-lg">图像识别平台</h1>
              <p className="text-xs text-gray-500">AI-Powered Detection System</p>
            </div>
          </div>

          {/* 移动端菜单按钮 */}
          <button
            onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
            className="lg:hidden p-2 hover:bg-gray-100 rounded-lg transition-colors"
          >
            {isMobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>

          {/* 桌面端右侧信息 */}
          <div className="hidden lg:flex items-center gap-4">
            <div className="text-right">
              <p className="text-sm text-gray-700">管理员</p>
              <p className="text-xs text-gray-500">admin@system.com</p>
            </div>
            <div className="w-10 h-10 bg-gradient-to-br from-purple-500 to-pink-500 rounded-full flex items-center justify-center text-white">
              A
            </div>
          </div>
        </div>
      </header>

      <div className="flex flex-1">
        {/* 侧边栏 */}
        <AnimatePresence>
          {(isMobileMenuOpen || true) && (
            <motion.aside
              initial={{ x: -280 }}
              animate={{ x: 0 }}
              exit={{ x: -280 }}
              className={`
                ${isMobileMenuOpen ? 'fixed inset-y-0 left-0 z-40' : 'hidden lg:block'}
                w-64 bg-white border-r border-gray-200 shadow-sm
              `}
            >
              <nav className="p-4 space-y-2 mt-16 lg:mt-0">
                {menuItems.map((item) => {
                  const Icon = item.icon;
                  const isActive = selectedMenu === item.id;
                  
                  return (
                    <button
                      key={item.id}
                      onClick={() => {
                        setSelectedMenu(item.id);
                        setIsMobileMenuOpen(false);
                      }}
                      className={`
                        w-full flex items-center gap-3 px-4 py-3 rounded-lg transition-all
                        ${isActive 
                          ? 'bg-blue-50 text-blue-600' 
                          : 'text-gray-700 hover:bg-gray-100'
                        }
                      `}
                    >
                      <Icon className={`w-5 h-5 ${isActive ? 'text-blue-600' : 'text-gray-500'}`} />
                      <span>{item.label}</span>
                      {isActive && (
                        <motion.div
                          layoutId="activeIndicator"
                          className="ml-auto w-1.5 h-8 bg-blue-600 rounded-full"
                        />
                      )}
                    </button>
                  );
                })}
              </nav>

            </motion.aside>
          )}
        </AnimatePresence>

        {/* 移动端遮罩 */}
        {isMobileMenuOpen && (
          <div
            onClick={() => setIsMobileMenuOpen(false)}
            className="fixed inset-0 bg-black/50 z-30 lg:hidden"
          />
        )}

        {/* 主内容区 */}
        <main className="flex-1 p-6 lg:p-8 overflow-auto">
          <AnimatePresence mode="wait">
            <motion.div
              key={selectedMenu}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
            >
              {activeMenuItem?.component || (
                <div className="bg-white rounded-lg p-12 shadow-sm text-center">
                  <div className="text-gray-400 mb-4">
                    <activeMenuItem.icon className="w-16 h-16 mx-auto" />
                  </div>
                  <h2 className="mb-2">{activeMenuItem?.label}</h2>
                  <p className="text-gray-500">该功能正在开发中，敬请期待...</p>
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
}
