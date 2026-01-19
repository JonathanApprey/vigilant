'use client'

import { useEffect, useRef, useState, useCallback } from 'react'

interface BBox {
    x1: number
    y1: number
    x2: number
    y2: number
}

interface Detection {
    label: string
    confidence: number
    bbox: BBox
}

interface VideoPlayerProps {
    streamId: string
    detections?: Detection[]
    showDetections?: boolean
}

export function VideoPlayer({ streamId, detections = [], showDetections = true }: VideoPlayerProps) {
    const canvasRef = useRef<HTMLCanvasElement>(null)
    const wsRef = useRef<WebSocket | null>(null)
    const [isConnected, setIsConnected] = useState(false)
    const [frameCount, setFrameCount] = useState(0)

    // Color palette for different detection labels
    const getColorForLabel = useCallback((label: string) => {
        const colors = [
            '#22c55e', // green
            '#ef4444', // red
            '#3b82f6', // blue
            '#f59e0b', // amber
            '#8b5cf6', // violet
            '#ec4899', // pink
            '#14b8a6', // teal
        ]
        const hash = label.split('').reduce((acc, char) => acc + char.charCodeAt(0), 0)
        return colors[hash % colors.length]
    }, [])

    // Draw frame and detections
    const drawFrame = useCallback((imageData: string, detects: Detection[]) => {
        const canvas = canvasRef.current
        if (!canvas) return

        const ctx = canvas.getContext('2d')
        if (!ctx) return

        const img = new Image()
        img.onload = () => {
            // Set canvas size to match image
            canvas.width = img.width
            canvas.height = img.height

            // Draw the frame
            ctx.drawImage(img, 0, 0)

            // Draw detection overlays
            if (showDetections && detects.length > 0) {
                detects.forEach((det) => {
                    const color = getColorForLabel(det.label)
                    const x = det.bbox.x1 * img.width
                    const y = det.bbox.y1 * img.height
                    const w = (det.bbox.x2 - det.bbox.x1) * img.width
                    const h = (det.bbox.y2 - det.bbox.y1) * img.height

                    // Draw bounding box
                    ctx.strokeStyle = color
                    ctx.lineWidth = 2
                    ctx.strokeRect(x, y, w, h)

                    // Draw label background
                    const labelText = `${det.label} (${(det.confidence * 100).toFixed(0)}%)`
                    ctx.font = 'bold 12px Inter, sans-serif'
                    const textMetrics = ctx.measureText(labelText)
                    const labelHeight = 18
                    const padding = 4

                    ctx.fillStyle = color
                    ctx.fillRect(x, y - labelHeight - 2, textMetrics.width + padding * 2, labelHeight)

                    // Draw label text
                    ctx.fillStyle = '#ffffff'
                    ctx.fillText(labelText, x + padding, y - 6)
                })
            }
        }
        img.src = `data:image/jpeg;base64,${imageData}`
    }, [showDetections, getColorForLabel])

    // WebSocket connection
    useEffect(() => {
        const wsUrl = `${process.env.NEXT_PUBLIC_WS_URL || 'ws://localhost:8000'}/api/streams/${streamId}/ws`

        const connect = () => {
            console.log(`Connecting to stream: ${streamId}`)
            const ws = new WebSocket(wsUrl)

            ws.onopen = () => {
                console.log(`Connected to stream: ${streamId}`)
                setIsConnected(true)
            }

            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data)

                    if (data.type === 'heartbeat') {
                        // Ignore heartbeats
                        return
                    }

                    if (data.frame) {
                        setFrameCount(data.frame_number || 0)
                        drawFrame(data.frame, detections)
                    }
                } catch (e) {
                    console.error('Error parsing frame data:', e)
                }
            }

            ws.onclose = () => {
                console.log(`Disconnected from stream: ${streamId}`)
                setIsConnected(false)

                // Attempt to reconnect after 3 seconds
                setTimeout(() => {
                    if (document.visibilityState === 'visible') {
                        connect()
                    }
                }, 3000)
            }

            ws.onerror = (error) => {
                console.error('WebSocket error:', error)
            }

            wsRef.current = ws
        }

        connect()

        // Cleanup on unmount
        return () => {
            if (wsRef.current) {
                wsRef.current.close()
            }
        }
    }, [streamId, drawFrame, detections])

    // Send ping to keep connection alive
    useEffect(() => {
        const interval = setInterval(() => {
            if (wsRef.current?.readyState === WebSocket.OPEN) {
                wsRef.current.send('ping')
            }
        }, 30000)

        return () => clearInterval(interval)
    }, [])

    return (
        <div className="relative w-full h-full bg-dark-950">
            <canvas
                ref={canvasRef}
                className="w-full h-full object-contain"
            />

            {/* Connection status overlay */}
            {!isConnected && (
                <div className="absolute inset-0 flex items-center justify-center bg-dark-900/80">
                    <div className="text-center">
                        <div className="w-8 h-8 mx-auto mb-2 border-2 border-primary-500 border-t-transparent rounded-full animate-spin" />
                        <p className="text-sm text-dark-400">Connecting...</p>
                    </div>
                </div>
            )}

            {/* Frame counter */}
            <div className="absolute bottom-2 right-2 px-2 py-1 rounded bg-dark-900/80 text-xs text-dark-400 font-mono">
                Frame: {frameCount}
            </div>
        </div>
    )
}
