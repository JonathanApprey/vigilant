'use client'

import { Bell, AlertTriangle, CheckCircle, Clock } from 'lucide-react'

interface Alert {
    id: string
    stream_id: string
    label: string
    confidence: number
    timestamp: number
}

interface AlertLogProps {
    alerts: Alert[]
}

export function AlertLog({ alerts }: AlertLogProps) {
    const formatTime = (timestamp: number) => {
        const date = new Date(timestamp * 1000)
        return date.toLocaleTimeString('en-US', {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit'
        })
    }

    const getConfidenceColor = (confidence: number) => {
        if (confidence >= 0.8) return 'text-green-400'
        if (confidence >= 0.5) return 'text-yellow-400'
        return 'text-red-400'
    }

    return (
        <div className="h-full flex flex-col">
            {/* Header */}
            <div className="px-4 py-3 border-b border-dark-700 flex items-center justify-between">
                <div className="flex items-center gap-2">
                    <Bell className="w-5 h-5 text-primary-400" />
                    <h3 className="font-semibold text-white">Detection Alerts</h3>
                    <span className="px-2 py-0.5 rounded-full bg-primary-500/20 text-primary-400 text-xs font-medium">
                        {alerts.length}
                    </span>
                </div>
                <div className="flex items-center gap-2 text-xs text-dark-400">
                    <Clock className="w-3.5 h-3.5" />
                    Live Updates
                </div>
            </div>

            {/* Alert List */}
            <div className="flex-1 overflow-y-auto">
                {alerts.length === 0 ? (
                    <div className="h-full flex items-center justify-center text-dark-500">
                        <div className="text-center">
                            <CheckCircle className="w-8 h-8 mx-auto mb-2 opacity-50" />
                            <p className="text-sm">No alerts yet</p>
                        </div>
                    </div>
                ) : (
                    <div className="divide-y divide-dark-700/50">
                        {alerts.map((alert) => (
                            <div
                                key={alert.id}
                                className="px-4 py-3 hover:bg-dark-800/30 transition-colors animate-fadeIn"
                            >
                                <div className="flex items-start gap-3">
                                    <div className="mt-0.5 p-1.5 rounded-lg bg-red-500/20 text-red-400">
                                        <AlertTriangle className="w-4 h-4" />
                                    </div>
                                    <div className="flex-1 min-w-0">
                                        <div className="flex items-center justify-between gap-2">
                                            <span className="font-medium text-white truncate">
                                                {alert.label}
                                            </span>
                                            <span className={`text-sm font-mono ${getConfidenceColor(alert.confidence)}`}>
                                                {(alert.confidence * 100).toFixed(0)}%
                                            </span>
                                        </div>
                                        <div className="flex items-center gap-2 mt-1 text-xs text-dark-400">
                                            <span className="font-mono">{alert.stream_id.slice(0, 12)}...</span>
                                            <span>•</span>
                                            <span>{formatTime(alert.timestamp)}</span>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    )
}
