import React from 'react';
import { AlertTriangle, RotateCw } from 'lucide-react';

export class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, errorMessage: '' };
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      errorMessage: error?.message || 'Unexpected rendering error occurred.',
    };
  }

  componentDidCatch(error, info) {
    console.error('CloudShield UI ErrorBoundary caught error:', error, info);
  }

  handleReload = () => {
    this.setState({ hasError: false, errorMessage: '' });
    window.location.href = '/';
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen bg-[#050811] text-slate-100 flex items-center justify-center p-6">
          <div className="cyber-card max-w-md w-full p-6 rounded-2xl border-rose-500/40 text-center space-y-4">
            <div className="w-12 h-12 rounded-xl bg-rose-500/15 border border-rose-500/30 flex items-center justify-center text-rose-400 mx-auto">
              <AlertTriangle size={22} />
            </div>
            <div>
              <h2 className="font-heading text-lg font-bold text-white">Interface Recovery Mode</h2>
              <p className="text-xs font-mono text-slate-400 mt-1">{this.state.errorMessage}</p>
            </div>
            <button type="button" onClick={this.handleReload} className="btn-cyan text-xs mx-auto">
              <RotateCw size={14} />
              <span>Return to Dashboard</span>
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
