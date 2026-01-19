'use client'

import { useState, useEffect } from 'react'
import { Header } from '@/components/Header'
import { StreamGrid } from '@/components/StreamGrid'
import { ConfigPanel } from '@/components/ConfigPanel'
import { AlertLog } from '@/components/AlertLog'
import { StatusBar } from '@/components/StatusBar'
import { useApi } from '@/lib/useApi'

export default function Dashboard() {
    const { streams, alerts, createStream, setConfig, isConnected } = useApi()
    const [selectedStream, setSelectedStream] = useState<string | null>(null)
    const [showConfig, setShowConfig] = useState(false)

    // Create a default mock stream on first load
    useEffect(() => {
        if (streams.length === 0 && isConnected) {
            createStream({
                stream_id: 'demo-stream-1',
                stream_type: 'mock',
                name: 'Demo Camera 1',
                fps: 10,
                width: 640,
                height: 480
            })
        }
    }, [isConnected, streams.length])

    return (
        <div className="flex flex-col h-screen">
            {/* Header */}
            <Header
                onAddStream={() => createStream({
                    stream_id: `stream-${Date.now()}`,
                    stream_type: 'mock',
                    name: `Camera ${streams.length + 1}`,
                    fps: 10
                })}
                onToggleConfig={() => setShowConfig(!showConfig)}
                isConfigOpen={showConfig}
            />

            {/* Main Content */}
            <div className="flex-1 flex overflow-hidden">
                {/* Stream Grid */}
                <div className={`flex-1 p-4 overflow-auto transition-all duration-300 ${showConfig ? 'mr-80' : ''}`}>
                    <StreamGrid
                        streams={streams}
                        selectedStream={selectedStream}
                        onSelectStream={setSelectedStream}
                    />
                </div>

                {/* Config Panel (Slide-in) */}
                <div className={`fixed right-0 top-16 bottom-12 w-80 glass border-l border-dark-700 transform transition-transform duration-300 overflow-hidden ${showConfig ? 'translate-x-0' : 'translate-x-full'}`}>
                    <ConfigPanel
                        selectedStream={selectedStream}
                        onSaveConfig={setConfig}
                    />
                </div>
            </div>

            {/* Alert Log (Bottom) */}
            <div className="h-48 border-t border-dark-700 glass overflow-hidden">
                <AlertLog alerts={alerts} />
            </div>

            {/* Status Bar */}
            <StatusBar
                isConnected={isConnected}
                streamCount={streams.length}
                alertCount={alerts.length}
            />
        </div>
    )
}
