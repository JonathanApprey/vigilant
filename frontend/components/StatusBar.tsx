'use client'

import { Wifi, WifiOff, Camera, AlertTriangle } from 'lucide-react'

interface StatusBarProps {
    isConnected: boolean
    streamCount: number
    alertCount: number
}

export function StatusBar({ isConnected, streamCount, alertCount }: StatusBarProps) {
    return (
        <div className="h-8 bg-dark-950 border-t border-dark-800 flex items-center justify-between px-4 text-xs">
            {/* Left side - Connection status */}
            <div className="flex items-center gap-4">
                <div className="flex items-center gap-1.5">
                    {isConnected ? (
                        <>
                            <Wifi className="w-3.5 h-3.5 text-green-400" />
                            <span className="text-green-400">Connected</span>
                        </>
                    ) : (
                        <>
                            <WifiOff className="w-3.5 h-3.5 text-red-400" />
                            <span className="text-red-400">Disconnected</span>
                        </>
                    )}
                </div>

                <div className="w-px h-3 bg-dark-700" />

                <div className="flex items-center gap-1.5 text-dark-400">
                    <Camera className="w-3.5 h-3.5" />
                    <span>{streamCount} stream{streamCount !== 1 ? 's' : ''}</span>
                </div>

                <div className="flex items-center gap-1.5 text-dark-400">
                    <AlertTriangle className="w-3.5 h-3.5" />
                    <span>{alertCount} alert{alertCount !== 1 ? 's' : ''}</span>
                </div>
            </div>

            {/* Right side - Version & powered by */}
            <div className="flex items-center gap-3 text-dark-500">
                <span>Vigilant v1.0.0</span>
                <span>•</span>
                <span>Powered by OWL-ViT</span>
            </div>
        </div>
    )
}
