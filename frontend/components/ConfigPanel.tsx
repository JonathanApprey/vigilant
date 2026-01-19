'use client'

import { useState, useCallback } from 'react'
import { Plus, X, Save, Search, Trash2 } from 'lucide-react'

interface InspectionConfig {
    stream_id: string
    prompts: string[]
    confidence_threshold: number
    interval_ms: number
    enabled: boolean
}

interface ConfigPanelProps {
    selectedStream: string | null
    onSaveConfig: (config: InspectionConfig) => void
}

export function ConfigPanel({ selectedStream, onSaveConfig }: ConfigPanelProps) {
    const [prompts, setPrompts] = useState<string[]>(['person', 'damaged part'])
    const [newPrompt, setNewPrompt] = useState('')
    const [confidenceThreshold, setConfidenceThreshold] = useState(0.3)
    const [intervalMs, setIntervalMs] = useState(500)
    const [enabled, setEnabled] = useState(true)

    const addPrompt = useCallback(() => {
        if (newPrompt.trim() && !prompts.includes(newPrompt.trim())) {
            setPrompts([...prompts, newPrompt.trim()])
            setNewPrompt('')
        }
    }, [newPrompt, prompts])

    const removePrompt = useCallback((index: number) => {
        setPrompts(prompts.filter((_, i) => i !== index))
    }, [prompts])

    const handleSave = useCallback(() => {
        if (!selectedStream) return

        onSaveConfig({
            stream_id: selectedStream,
            prompts,
            confidence_threshold: confidenceThreshold,
            interval_ms: intervalMs,
            enabled
        })
    }, [selectedStream, prompts, confidenceThreshold, intervalMs, enabled, onSaveConfig])

    return (
        <div className="h-full flex flex-col">
            {/* Header */}
            <div className="p-4 border-b border-dark-700">
                <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                    <Search className="w-5 h-5 text-primary-400" />
                    Inspection Config
                </h2>
                <p className="text-sm text-dark-400 mt-1">
                    Define what to detect in the video stream
                </p>
            </div>

            {/* Content */}
            <div className="flex-1 overflow-y-auto p-4 space-y-6">
                {/* Stream Selection */}
                <div>
                    <label className="block text-sm font-medium text-dark-300 mb-2">
                        Selected Stream
                    </label>
                    <div className="px-3 py-2 rounded-lg bg-dark-800/50 border border-dark-700 text-dark-400">
                        {selectedStream || 'No stream selected'}
                    </div>
                </div>

                {/* Detection Prompts */}
                <div>
                    <label className="block text-sm font-medium text-dark-300 mb-2">
                        Detection Prompts
                    </label>
                    <p className="text-xs text-dark-500 mb-3">
                        Add text descriptions of objects/defects to detect
                    </p>

                    {/* Prompt Tags */}
                    <div className="flex flex-wrap gap-2 mb-3">
                        {prompts.map((prompt, index) => (
                            <div
                                key={index}
                                className="flex items-center gap-1 px-2 py-1 rounded-lg bg-primary-500/20 border border-primary-500/30 text-primary-300 text-sm"
                            >
                                <span>{prompt}</span>
                                <button
                                    onClick={() => removePrompt(index)}
                                    className="p-0.5 rounded hover:bg-primary-500/30 transition-colors"
                                >
                                    <X className="w-3 h-3" />
                                </button>
                            </div>
                        ))}
                    </div>

                    {/* Add Prompt Input */}
                    <div className="flex gap-2">
                        <input
                            type="text"
                            value={newPrompt}
                            onChange={(e) => setNewPrompt(e.target.value)}
                            onKeyDown={(e) => e.key === 'Enter' && addPrompt()}
                            placeholder="e.g., missing screw"
                            className="flex-1 px-3 py-2 rounded-lg bg-dark-800/50 border border-dark-700 text-white placeholder-dark-500 text-sm focus:outline-none focus:border-primary-500 transition-colors"
                        />
                        <button
                            onClick={addPrompt}
                            className="p-2 rounded-lg bg-primary-600 hover:bg-primary-500 text-white transition-colors"
                        >
                            <Plus className="w-5 h-5" />
                        </button>
                    </div>
                </div>

                {/* Confidence Threshold */}
                <div>
                    <div className="flex items-center justify-between mb-2">
                        <label className="text-sm font-medium text-dark-300">
                            Confidence Threshold
                        </label>
                        <span className="text-sm text-primary-400 font-mono">
                            {(confidenceThreshold * 100).toFixed(0)}%
                        </span>
                    </div>
                    <input
                        type="range"
                        min="0"
                        max="100"
                        value={confidenceThreshold * 100}
                        onChange={(e) => setConfidenceThreshold(parseInt(e.target.value) / 100)}
                        className="w-full h-2 rounded-lg appearance-none bg-dark-700 cursor-pointer accent-primary-500"
                    />
                    <div className="flex justify-between text-xs text-dark-500 mt-1">
                        <span>Low (more detections)</span>
                        <span>High (fewer, confident)</span>
                    </div>
                </div>

                {/* Detection Interval */}
                <div>
                    <label className="block text-sm font-medium text-dark-300 mb-2">
                        Detection Interval (ms)
                    </label>
                    <input
                        type="number"
                        value={intervalMs}
                        onChange={(e) => setIntervalMs(parseInt(e.target.value) || 500)}
                        min={100}
                        max={5000}
                        step={100}
                        className="w-full px-3 py-2 rounded-lg bg-dark-800/50 border border-dark-700 text-white text-sm focus:outline-none focus:border-primary-500 transition-colors"
                    />
                    <p className="text-xs text-dark-500 mt-1">
                        Time between detection runs (lower = more CPU usage)
                    </p>
                </div>

                {/* Enable Toggle */}
                <div className="flex items-center justify-between">
                    <div>
                        <label className="text-sm font-medium text-dark-300">
                            Enable Detection
                        </label>
                        <p className="text-xs text-dark-500">Run inference on this stream</p>
                    </div>
                    <button
                        onClick={() => setEnabled(!enabled)}
                        className={`
              relative w-12 h-6 rounded-full transition-colors
              ${enabled ? 'bg-primary-600' : 'bg-dark-700'}
            `}
                    >
                        <div
                            className={`
                absolute top-1 w-4 h-4 rounded-full bg-white transition-transform
                ${enabled ? 'translate-x-7' : 'translate-x-1'}
              `}
                        />
                    </button>
                </div>
            </div>

            {/* Footer Actions */}
            <div className="p-4 border-t border-dark-700 space-y-2">
                <button
                    onClick={handleSave}
                    disabled={!selectedStream}
                    className="w-full flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-primary-600 hover:bg-primary-500 disabled:bg-dark-700 disabled:text-dark-500 text-white font-medium transition-colors"
                >
                    <Save className="w-4 h-4" />
                    Save Configuration
                </button>
                <button
                    onClick={() => setPrompts([])}
                    className="w-full flex items-center justify-center gap-2 px-4 py-2 rounded-lg bg-dark-800 hover:bg-dark-700 text-dark-300 transition-colors"
                >
                    <Trash2 className="w-4 h-4" />
                    Clear Prompts
                </button>
            </div>
        </div>
    )
}
