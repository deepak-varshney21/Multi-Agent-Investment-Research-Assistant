import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { motion } from 'framer-motion';
import { Sidebar } from '@/components/layout/Sidebar';
import { Navbar } from '@/components/layout/Navbar';
import { TooltipProvider } from '@/components/ui/tooltip';
import { useApp } from '@/context/AppContext';
import { cn } from '@/utils/cn';

export function DashboardLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const { settings } = useApp();

  return (
    <TooltipProvider>
      <div
        className={cn(
          'flex min-h-screen w-full text-zinc-100',
          settings.surfaceTheme === 'midnight' ? 'bg-[#06070a]' : 'bg-[#09090b]'
        )}
      >
        <Sidebar
          collapsed={collapsed}
          onToggleCollapse={() => setCollapsed((prev) => !prev)}
          mobileOpen={mobileOpen}
          onCloseMobile={() => setMobileOpen(false)}
        />

        <div className="flex min-w-0 flex-1 flex-col">
          <Navbar onOpenMobileMenu={() => setMobileOpen(true)} />
          <main
            className={cn(
              'mx-auto w-full max-w-[1600px] flex-1 px-4 py-6 sm:px-6 lg:px-8',
              settings.compactDensity && 'py-4'
            )}
          >
            <motion.div
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.18 }}
            >
              <Outlet />
            </motion.div>
          </main>
        </div>
      </div>
    </TooltipProvider>
  );
}
