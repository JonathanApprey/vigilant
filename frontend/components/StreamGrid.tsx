'use client'

import { VideoPlayer } from './VideoPlayer'
import { Camera, Signal, AlertTriangle } from 'lucide-react'

interface Stream {
    stream_id: string
    name: string
    type: string
    status: string
    frame_count: number
    error?: string
}

interface StreamGridProps {
    streams: Stream[]
    selectedStream: string | null
    onSelectStream: (id: string | null) => void
}

export function StreamGrid({ streams, selectedStream, onSelectStream }: StreamGridProps) {
    if (streams.length === 0) {
        return (
            <div className="h-full flex items-center justify-center">
                <div className="text-center">
                    <div className="w-20 h-20 mx-auto mb-4 rounded-full bg-dark-800 flex items-center justify-center">
                        <Camera className="w-10 h-10 text-dark-500" />
                    </div>
                    <h3 className="text-lg font-medium text-dark-300 mb-2">No Active Streams</h3>
                    <p className="text-sm text-dark-500">
                        Click "Add Stream" to start monitoring
                    </p>
                </div>
            </div>
        )
    }

    return (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {streams.map((stream) => (
                <div
                    key={stream.stream_id}
                    onClick={() => onSelectStream(
                        selectedStream === stream.stream_id ? null : stream.stream_id
                    )}
                    className={`
            relative group overflow-hidden rounded-xl cursor-pointer
            transition-all duration-200
            ${selectedStream === stream.stream_id
                            ? 'ring-2 ring-primary-500 shadow-lg shadow-primary-500/20'
                            : 'hover:ring-1 hover:ring-dark-500'
                        }
          `}
                >
                    {/* Video Feed */}
                    <div className="aspect-video bg-dark-900 relative">
                        <VideoPlayer streamId={stream.stream_id} />

                        {/* Overlay indicators */}
                        <div className="absolute top-3 left-3 flex items-center gap-2">
                            <div className={`
                flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium
                ${stream.status === 'connected'
                                    ? 'bg-green-500/20 text-green-400 border border-green-500/30'
                                    : stream.status === 'connecting'
                                        ? 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30'
                                        : 'bg-red-500/20 text-red-400 border border-red-500/30'
                                }
              `}>
                                <Signal className="w-3 h-3" />
                                {stream.status}
                            </div>
                        </div>

                        {/* Error indicator */}
                        {stream.error && (
                            <div className="absolute top-3 right-3">
                                <div className="p-1.5 rounded-full bg-red-500/20 text-red-400">
                                    <AlertTriangle className="w-4 h-4" />
                                </div>
                            </div>
                        )}
                    </div>

                    {/* Stream Info */}
                    <div className="p-3 bg-dark-800/80 backdrop-blur">
                        <div className="flex items-center justify-between">
                            <div>
                                <h4 className="font-medium text-white">{stream.name}</h4>
                                <p className="text-xs text-dark-400 mt-0.5">
                                    {stream.type.toUpperCase()} • {stream.frame_count} frames
                                </p>
                            </div>
                            <div className="text-xs text-dark-400 font-mono">
                                {stream.stream_id.slice(0, 8)}...
                            </div>
                        </div>
                    </div>
                </div>
            ))}
        </div>
    )
}
