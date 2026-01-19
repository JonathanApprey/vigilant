'use client'

import { Eye, Plus, Settings, Activity } from 'lucide-react'

interface HeaderProps {
    onAddStream: () => void
    onToggleConfig: () => void
    isConfigOpen: boolean
}

export function Header({ onAddStream, onToggleConfig, isConfigOpen }: HeaderProps) {
    return (
        <header className="h-16 glass border-b border-dark-700 flex items-center justify-between px-6">
            {/* Logo & Title */}
            <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-primary-500 to-primary-700 flex items-center justify-center shadow-lg">
                    <Eye className="w-6 h-6 text-white" />
                </div>
                <div>
                    <h1 className="text-xl font-bold text-white">Vigilant</h1>
                    <p className="text-xs text-dark-400">AI Visual Inspection</p>
                </div>
            </div>

            {/* Center - Status Indicator */}
            <div className="flex items-center gap-2">
                <div className="flex items-center gap-2 px-4 py-2 rounded-full bg-dark-800/50 border border-dark-700">
                    <Activity className="w-4 h-4 text-primary-400 animate-pulse" />
                    <span className="text-sm text-dark-300">Live Monitoring Active</span>
                </div>
            </div>

            {/* Actions */}
            <div className="flex items-center gap-3">
                <button
                    onClick={onAddStream}
                    className="flex items-center gap-2 px-4 py-2 rounded-lg bg-primary-600 hover:bg-primary-500 text-white font-medium transition-colors"
                >
                    <Plus className="w-4 h-4" />
                    <span>Add Stream</span>
                </button>

                <button
                    onClick={onToggleConfig}
                    className={`p-2 rounded-lg transition-colors ${isConfigOpen
                            ? 'bg-primary-600 text-white'
                            : 'bg-dark-800 text-dark-300 hover:text-white hover:bg-dark-700'
                        }`}
                >
                    <Settings className="w-5 h-5" />
                </button>
            </div>
        </header>
    )
}
