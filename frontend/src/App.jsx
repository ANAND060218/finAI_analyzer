import React, { useState, useEffect, useCallback, useRef, useMemo } from 'react';
import { BrowserRouter, Routes, Route, useNavigate, useParams } from 'react-router-dom';
import {
    LineChart, Line, BarChart, Bar, AreaChart, Area,
    XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
    PieChart, Pie, Cell, RadarChart, PolarGrid, PolarAngleAxis,
    PolarRadiusAxis, Radar
} from 'recharts';
import { searchCompanies, getFullAnalysis, compareCompanies, refreshCompanyData } from './lib/api';
import './styles/index.css';

// ── Formatting Helpers ─────────────────────────────────────────────────────

function fmt(value, decimals = 1) {
    if (value == null || isNaN(value)) return '—';
    if (Math.abs(value) >= 100000) return (value / 100000).toFixed(decimals) + 'L';
    if (Math.abs(value) >= 1000) return value.toLocaleString('en-IN', { maximumFractionDigits: decimals });
    return Number(value).toFixed(decimals);
}

function fmtCr(value) {
    if (value == null || isNaN(value)) return '—';
    if (Math.abs(value) >= 100000) return '₹' + (value / 100000).toFixed(1) + 'L Cr';
    return '₹' + Number(value).toLocaleString('en-IN', { maximumFractionDigits: 0 }) + ' Cr';
}

function valClass(value) {
    if (value == null || isNaN(value)) return '';
    return value >= 0 ? 'positive' : 'negative';
}

function scoreColor(score) {
    if (score >= 75) return '#22c55e';
    if (score >= 55) return '#f59e0b';
    return '#ef4444';
}

function verdictClass(verdict) {
    if (verdict === 'INVEST') return 'verdict-invest';
    if (verdict === 'WATCH') return 'verdict-watch';
    return 'verdict-avoid';
}

// ── Debounced Search Hook ──────────────────────────────────────────────────

function useDebounce(value, delay) {
    const [debounced, setDebounced] = useState(value);
    useEffect(() => {
        const t = setTimeout(() => setDebounced(value), delay);
        return () => clearTimeout(t);
    }, [value, delay]);
    return debounced;
}

// ── Score Gauge Component ──────────────────────────────────────────────────

function ScoreGauge({ score, size = 120, label, showLabel = true }) {
    const radius = (size - 16) / 2;
    const circumference = 2 * Math.PI * radius;
    const progress = (score / 100) * circumference;
    const color = scoreColor(score);

    return (
        <div className="score-gauge" style={{ width: size, height: size + (showLabel ? 28 : 0) }}>
            <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
                <circle
                    cx={size / 2} cy={size / 2} r={radius}
                    fill="none" stroke="rgba(148,163,184,0.15)" strokeWidth="8"
                />
                <circle
                    cx={size / 2} cy={size / 2} r={radius}
                    fill="none" stroke={color} strokeWidth="8"
                    strokeDasharray={`${progress} ${circumference}`}
                    strokeLinecap="round"
                    transform={`rotate(-90 ${size / 2} ${size / 2})`}
                    style={{ transition: 'stroke-dasharray 1s ease' }}
                />
                <text x={size / 2} y={size / 2 + 1} textAnchor="middle" dominantBaseline="middle"
                    fill={color} fontSize={size * 0.28} fontWeight="700">
                    {Math.round(score)}
                </text>
            </svg>
            {showLabel && label && <div className="gauge-label">{label}</div>}
        </div>
    );
}

// ── Search Component ───────────────────────────────────────────────────────

function SearchBar({ onSelect, onCompare, large, placeholder }) {
    const [query, setQuery] = useState('');
    const [results, setResults] = useState([]);
    const [open, setOpen] = useState(false);
    const [loading, setLoading] = useState(false);
    const debouncedQuery = useDebounce(query, 250);
    const wrapperRef = useRef(null);

    useEffect(() => {
        if (!debouncedQuery || debouncedQuery.length < 1) {
            setResults([]);
            setOpen(false);
            return;
        }
        setLoading(true);
        searchCompanies(debouncedQuery)
            .then(res => { setResults(res); setOpen(true); })
            .catch(() => setResults([]))
            .finally(() => setLoading(false));
    }, [debouncedQuery]);

    useEffect(() => {
        function handleClickOutside(e) {
            if (wrapperRef.current && !wrapperRef.current.contains(e.target)) setOpen(false);
        }
        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, []);

    return (
        <div className={`search-container ${large ? 'home-search' : ''}`} ref={wrapperRef}>
            <div className="search-input-wrapper">
                <span className="search-icon">🔍</span>
                <input
                    type="text"
                    className="search-input"
                    placeholder={placeholder || "Search company name or symbol..."}
                    value={query}
                    onChange={e => setQuery(e.target.value)}
                    onFocus={() => results.length > 0 && setOpen(true)}
                />
                {loading && <span className="search-spinner" />}
            </div>
            {open && results.length > 0 && (
                <div className="search-dropdown">
                    {results.map((r, i) => (
                        <div key={i} className="search-result-item"
                            onClick={() => { onSelect(r.symbol || r.slug); setQuery(''); setOpen(false); }}>
                            <div className="result-info">
                                <div className="result-name">{r.name}</div>
                                <div className="result-symbol">{r.symbol || r.slug}</div>
                            </div>
                            {onCompare && (
                                <button className="add-compare-btn" onClick={e => {
                                    e.stopPropagation();
                                    onCompare(r.symbol || r.slug, r.name);
                                    setQuery('');
                                    setOpen(false);
                                }}>
                                    + Compare
                                </button>
                            )}
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}

// ── Navbar ─────────────────────────────────────────────────────────────────

function Navbar({ compareList, onCompareNavigate }) {
    const navigate = useNavigate();
    return (
        <nav className="navbar">
            <div className="navbar-brand" onClick={() => navigate('/')}>
                <div className="logo-icon">F</div>
                <h1>FinAI</h1>
            </div>
            <div className="navbar-actions">
                <SearchBar
                    onSelect={sym => navigate(`/company/${sym}`)}
                    onCompare={(sym) => { }}
                />
                {compareList && compareList.length > 0 && (
                    <button className="compare-badge" onClick={onCompareNavigate}>
                        ⚖️ Compare ({compareList.length})
                    </button>
                )}
            </div>
        </nav>
    );
}

// ── Home Page ──────────────────────────────────────────────────────────────

function HomePage({ compareList, setCompareList }) {
    const navigate = useNavigate();

    const addToCompare = (sym) => {
        if (!compareList.includes(sym) && compareList.length < 5) {
            setCompareList([...compareList, sym]);
        }
    };

    return (
        <div>
            <div className="home-hero">
                <h2>
                    AI‑Powered <span className="gradient-text">Fundamental Analysis</span>
                </h2>
                <p>
                    Comprehensive financial scoring, red flag detection, and investment verdicts
                    for 2400+ Indian listed companies.
                </p>
                <SearchBar
                    large
                    onSelect={sym => navigate(`/company/${sym}`)}
                    onCompare={(sym) => addToCompare(sym)}
                />

                {compareList.length > 0 && (
                    <div className="home-compare-bar">
                        <div className="compare-chips-row">
                            {compareList.map(sym => (
                                <div key={sym} className="company-chip">
                                    <span>{sym}</span>
                                    <button className="chip-remove" onClick={() =>
                                        setCompareList(compareList.filter(s => s !== sym))
                                    }>×</button>
                                </div>
                            ))}
                        </div>
                        {compareList.length >= 2 && (
                            <button className="btn btn-primary" onClick={() => navigate('/compare')}>
                                ⚖️ Compare {compareList.length} Companies
                            </button>
                        )}
                        {compareList.length < 2 && (
                            <span className="text-muted" style={{ fontSize: 13 }}>
                                Add {2 - compareList.length} more to compare
                            </span>
                        )}
                    </div>
                )}
            </div>

            <div className="features-grid">
                <div className="feature-card">
                    <div className="icon">📊</div>
                    <h3>10+ Years Financials</h3>
                    <p>Complete P&L, Balance Sheet, Cash Flow statements going back over a decade.</p>
                </div>
                <div className="feature-card">
                    <div className="icon">🎯</div>
                    <h3>Investment Scoring</h3>
                    <p>AI-computed quality, growth, valuation, and risk scores with an overall verdict.</p>
                </div>
                <div className="feature-card">
                    <div className="icon">⚖️</div>
                    <h3>Compare Companies</h3>
                    <p>Side-by-side comparison of up to 5 companies with scored ranking and charts.</p>
                </div>
                <div className="feature-card">
                    <div className="icon">🚩</div>
                    <h3>Red Flag Detection</h3>
                    <p>Automated detection of financial warning signs — debt, margins, cash flows.</p>
                </div>
                <div className="feature-card">
                    <div className="icon">📋</div>
                    <h3>Analysis Reports</h3>
                    <p>Downloadable reports with verdicts, bull/bear cases, and risk assessments.</p>
                </div>
                <div className="feature-card">
                    <div className="icon">🧩</div>
                    <h3>Shareholding Patterns</h3>
                    <p>Track quarterly changes in promoter, FII, DII, and public shareholding.</p>
                </div>
            </div>
        </div>
    );
}

// ── Financial Table Component ──────────────────────────────────────────────

function FinancialTable({ data, columns, title }) {
    if (!data || data.length === 0) return <p className="text-muted" style={{ padding: 20 }}>No data available</p>;

    const fields = columns || Object.keys(data[0]).filter(k => k !== 'fiscal_year' && k !== 'period' && k !== 'id' && k !== 'company_id' && k !== 'created_at');

    const fieldLabels = {
        revenue: 'Sales', operating_profit: 'Operating Profit', opm_percent: 'OPM %',
        other_income: 'Other Income', interest: 'Interest', depreciation: 'Depreciation',
        pbt: 'Profit before tax', tax_percent: 'Tax %', net_profit: 'Net Profit',
        eps: 'EPS', dividend_payout: 'Dividend Payout %',
        equity_capital: 'Equity Capital', reserves: 'Reserves', borrowings: 'Borrowings',
        other_liabilities: 'Other Liabilities', total_liabilities: 'Total Liabilities',
        fixed_assets: 'Fixed Assets', cwip: 'CWIP', investments: 'Investments',
        other_assets: 'Other Assets', total_assets: 'Total Assets',
        operating_cash_flow: 'Operating Activity', investing_cash_flow: 'Investing Activity',
        financing_cash_flow: 'Financing Activity', net_cash_flow: 'Net Cash Flow',
        sales: 'Sales', expenses: 'Expenses',
        debtor_days: 'Debtor Days', inventory_days: 'Inventory Days',
        days_payable: 'Days Payable', cash_conversion_cycle: 'Cash Conversion Cycle',
        working_capital_days: 'Working Capital Days', roce_percent: 'ROCE %',
    };

    return (
        <div className="financial-table-wrapper">
            <table className="financial-table">
                <thead>
                    <tr>
                        <th>{title || 'Metric'}</th>
                        {data.map((d, i) => (
                            <th key={i}>{d.fiscal_year || d.period || ''}</th>
                        ))}
                    </tr>
                </thead>
                <tbody>
                    {fields.map(field => (
                        <tr key={field}>
                            <td>{fieldLabels[field] || field.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}</td>
                            {data.map((d, i) => {
                                const v = d[field];
                                return (
                                    <td key={i} className={valClass(v)}>
                                        {v != null ? fmt(v) : '—'}
                                    </td>
                                );
                            })}
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}

// ── Chart Components ───────────────────────────────────────────────────────

const CHART_COLORS = ['#6366f1', '#22c55e', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4'];

function RevenueChart({ data }) {
    if (!data || data.length === 0) return null;
    const chartData = data.map(d => ({
        year: d.fiscal_year,
        Revenue: d.revenue,
        'Net Profit': d.net_profit,
    })).filter(d => d.Revenue != null);

    return (
        <div className="chart-container">
            <h3>Revenue & Net Profit Trend</h3>
            <ResponsiveContainer width="100%" height={300}>
                <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="year" stroke="#64748b" fontSize={12} />
                    <YAxis stroke="#64748b" fontSize={12} tickFormatter={v => fmt(v, 0)} />
                    <Tooltip
                        contentStyle={{ background: '#1a1f2e', border: '1px solid rgba(148,163,184,0.1)', borderRadius: 8 }}
                        formatter={v => fmtCr(v)}
                    />
                    <Legend />
                    <Bar dataKey="Revenue" fill="#6366f1" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Net Profit" fill="#22c55e" radius={[4, 4, 0, 0]} />
                </BarChart>
            </ResponsiveContainer>
        </div>
    );
}

function ProfitMarginChart({ data }) {
    if (!data || data.length === 0) return null;
    const chartData = data.map(d => {
        const netMargin = (d.revenue && d.net_profit) ? ((d.net_profit / d.revenue) * 100) : null;
        return {
            year: d.fiscal_year,
            'OPM %': d.opm_percent,
            'Tax %': d.tax_percent,
            'Net Margin %': netMargin != null ? parseFloat(netMargin.toFixed(1)) : null,
        };
    }).filter(d => d['OPM %'] != null);
    if (chartData.length === 0) return null;

    return (
        <div className="chart-container">
            <h3>Margin Trends</h3>
            <ResponsiveContainer width="100%" height={300}>
                <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="year" stroke="#64748b" fontSize={12} />
                    <YAxis stroke="#64748b" fontSize={12} unit="%" />
                    <Tooltip contentStyle={{ background: '#1a1f2e', border: '1px solid rgba(148,163,184,0.1)', borderRadius: 8 }} />
                    <Legend />
                    <Line type="monotone" dataKey="OPM %" stroke="#6366f1" strokeWidth={2} dot={{ r: 4 }} />
                    <Line type="monotone" dataKey="Net Margin %" stroke="#22c55e" strokeWidth={2} dot={{ r: 4 }} />
                    <Line type="monotone" dataKey="Tax %" stroke="#f59e0b" strokeWidth={2} dot={{ r: 4 }} />
                </LineChart>
            </ResponsiveContainer>
        </div>
    );
}

function ShareholdingChart({ data }) {
    if (!data || data.length === 0) return null;
    const keys = ['promoters', 'fiis', 'diis', 'government', 'public'];
    const labels = { promoters: 'Promoters', fiis: 'FIIs', diis: 'DIIs', government: 'Government', public: 'Public' };
    const colors = { promoters: '#6366f1', fiis: '#22c55e', diis: '#f59e0b', government: '#8b5cf6', public: '#64748b' };
    const activeKeys = keys.filter(k => data.some(d => d[k] != null && d[k] > 0));

    return (
        <div className="chart-container">
            <h3>Shareholding Pattern</h3>
            <div className="shareholding-legend">
                {activeKeys.map(k => (
                    <span key={k} className="legend-item">
                        <span className="legend-dot" style={{ background: colors[k] }} />
                        {labels[k]}
                    </span>
                ))}
            </div>
            <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={data}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="period" stroke="#64748b" fontSize={11} />
                    <YAxis stroke="#64748b" fontSize={12} unit="%" />
                    <Tooltip contentStyle={{ background: '#1a1f2e', border: '1px solid rgba(148,163,184,0.1)', borderRadius: 8 }} />
                    {activeKeys.map(k => (
                        <Area key={k} type="monotone" dataKey={k} stackId="1"
                            stroke={colors[k]} fill={colors[k]} fillOpacity={0.6} name={labels[k]} />
                    ))}
                </AreaChart>
            </ResponsiveContainer>
        </div>
    );
}

// ── NEW: Cash Flow Chart ───────────────────────────────────────────────────

function CashFlowChart({ data }) {
    if (!data || data.length === 0) return null;
    const chartData = data.map(d => ({
        year: d.fiscal_year,
        'Operating': d.operating_cash_flow,
        'Investing': d.investing_cash_flow,
        'Financing': d.financing_cash_flow,
        'Net': d.net_cash_flow,
    })).filter(d => d['Operating'] != null);
    if (chartData.length === 0) return null;

    return (
        <div className="chart-container">
            <h3>Cash Flow Trend</h3>
            <ResponsiveContainer width="100%" height={300}>
                <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="year" stroke="#64748b" fontSize={12} />
                    <YAxis stroke="#64748b" fontSize={12} tickFormatter={v => fmt(v, 0)} />
                    <Tooltip contentStyle={{ background: '#1a1f2e', border: '1px solid rgba(148,163,184,0.1)', borderRadius: 8 }} formatter={v => fmtCr(v)} />
                    <Legend />
                    <Bar dataKey="Operating" fill="#22c55e" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Investing" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Financing" fill="#ef4444" radius={[4, 4, 0, 0]} />
                </BarChart>
            </ResponsiveContainer>
        </div>
    );
}

// ── NEW: Balance Sheet Composition Chart ───────────────────────────────────

function BalanceSheetChart({ data }) {
    if (!data || data.length === 0) return null;
    const chartData = data.map(d => ({
        year: d.fiscal_year,
        'Equity': (d.equity_capital || 0) + (d.reserves || 0),
        'Borrowings': d.borrowings,
        'Other Liab.': d.other_liabilities,
    })).filter(d => d['Equity'] > 0);
    if (chartData.length === 0) return null;

    return (
        <div className="chart-container">
            <h3>Balance Sheet Composition (Liabilities)</h3>
            <ResponsiveContainer width="100%" height={300}>
                <AreaChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="year" stroke="#64748b" fontSize={12} />
                    <YAxis stroke="#64748b" fontSize={12} tickFormatter={v => fmt(v, 0)} />
                    <Tooltip contentStyle={{ background: '#1a1f2e', border: '1px solid rgba(148,163,184,0.1)', borderRadius: 8 }} formatter={v => fmtCr(v)} />
                    <Legend />
                    <Area type="monotone" dataKey="Equity" stackId="bs" stroke="#6366f1" fill="#6366f1" fillOpacity={0.6} />
                    <Area type="monotone" dataKey="Borrowings" stackId="bs" stroke="#ef4444" fill="#ef4444" fillOpacity={0.5} />
                    <Area type="monotone" dataKey="Other Liab." stackId="bs" stroke="#f59e0b" fill="#f59e0b" fillOpacity={0.4} />
                </AreaChart>
            </ResponsiveContainer>
        </div>
    );
}

// ── NEW: EPS Trend Chart ──────────────────────────────────────────────────

function EPSTrendChart({ data }) {
    if (!data || data.length === 0) return null;
    const chartData = data.map(d => ({
        year: d.fiscal_year,
        EPS: d.eps,
        'Dividend Payout %': d.dividend_payout,
    })).filter(d => d.EPS != null);
    if (chartData.length === 0) return null;

    return (
        <div className="chart-container">
            <h3>EPS & Dividend Payout Trend</h3>
            <ResponsiveContainer width="100%" height={280}>
                <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="year" stroke="#64748b" fontSize={12} />
                    <YAxis yAxisId="eps" stroke="#6366f1" fontSize={12} />
                    <YAxis yAxisId="div" orientation="right" stroke="#22c55e" fontSize={12} unit="%" />
                    <Tooltip contentStyle={{ background: '#1a1f2e', border: '1px solid rgba(148,163,184,0.1)', borderRadius: 8 }} />
                    <Legend />
                    <Line yAxisId="eps" type="monotone" dataKey="EPS" stroke="#6366f1" strokeWidth={3} dot={{ r: 5, fill: '#6366f1' }} />
                    <Line yAxisId="div" type="monotone" dataKey="Dividend Payout %" stroke="#22c55e" strokeWidth={2} dot={{ r: 4 }} strokeDasharray="5 5" />
                </LineChart>
            </ResponsiveContainer>
        </div>
    );
}

// ── NEW: ROCE/ROE Trend Chart ─────────────────────────────────────────────

function ROCETrendChart({ ratios, company }) {
    if (!ratios || ratios.length === 0) return null;
    const chartData = ratios.map(d => ({
        year: d.fiscal_year,
        'ROCE %': d.roce_percent,
    })).filter(d => d['ROCE %'] != null);
    if (chartData.length === 0) return null;

    return (
        <div className="chart-container">
            <h3>ROCE Trend</h3>
            <ResponsiveContainer width="100%" height={280}>
                <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="year" stroke="#64748b" fontSize={12} />
                    <YAxis stroke="#64748b" fontSize={12} unit="%" />
                    <Tooltip contentStyle={{ background: '#1a1f2e', border: '1px solid rgba(148,163,184,0.1)', borderRadius: 8 }} />
                    <Legend />
                    <Line type="monotone" dataKey="ROCE %" stroke="#8b5cf6" strokeWidth={3} dot={{ r: 5, fill: '#8b5cf6' }} />
                </LineChart>
            </ResponsiveContainer>
        </div>
    );
}

// ── NEW: Quarterly Revenue & Profit Chart ─────────────────────────────────

function QuarterlyChart({ data }) {
    if (!data || data.length === 0) return null;
    const chartData = data.map(d => ({
        period: d.period,
        Sales: d.sales,
        'Net Profit': d.net_profit,
        'OPM %': d.opm_percent,
    })).filter(d => d.Sales != null);
    if (chartData.length === 0) return null;

    return (
        <div className="chart-container">
            <h3>Quarterly Revenue & Profit Trend</h3>
            <ResponsiveContainer width="100%" height={300}>
                <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="period" stroke="#64748b" fontSize={11} angle={-20} textAnchor="end" height={50} />
                    <YAxis stroke="#64748b" fontSize={12} tickFormatter={v => fmt(v, 0)} />
                    <Tooltip contentStyle={{ background: '#1a1f2e', border: '1px solid rgba(148,163,184,0.1)', borderRadius: 8 }} formatter={v => fmtCr(v)} />
                    <Legend />
                    <Bar dataKey="Sales" fill="#6366f1" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="Net Profit" fill="#22c55e" radius={[3, 3, 0, 0]} />
                </BarChart>
            </ResponsiveContainer>
        </div>
    );
}

// ── NEW: Debt-to-Equity Trend ─────────────────────────────────────────────

function DebtEquityChart({ balanceSheets }) {
    if (!balanceSheets || balanceSheets.length === 0) return null;
    const chartData = balanceSheets.map(d => {
        const equity = (d.equity_capital || 0) + (d.reserves || 0);
        return {
            year: d.fiscal_year,
            'D/E Ratio': equity > 0 ? parseFloat(((d.borrowings || 0) / equity).toFixed(2)) : null,
        };
    }).filter(d => d['D/E Ratio'] != null);
    if (chartData.length === 0) return null;

    return (
        <div className="chart-container">
            <h3>Debt-to-Equity Ratio Trend</h3>
            <ResponsiveContainer width="100%" height={250}>
                <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="year" stroke="#64748b" fontSize={12} />
                    <YAxis stroke="#64748b" fontSize={12} />
                    <Tooltip contentStyle={{ background: '#1a1f2e', border: '1px solid rgba(148,163,184,0.1)', borderRadius: 8 }} />
                    <Line type="monotone" dataKey="D/E Ratio" stroke="#ef4444" strokeWidth={2} dot={{ r: 4 }} />
                </LineChart>
            </ResponsiveContainer>
        </div>
    );
}

// ── NEW: Working Capital & Debtor Days Chart ─────────────────────────────

function WorkingCapitalChart({ data }) {
    if (!data || data.length === 0) return null;
    const chartData = data.map(d => ({
        year: d.fiscal_year,
        'Debtor Days': d.debtor_days,
        'Working Capital Days': d.working_capital_days,
        'CCC': d.cash_conversion_cycle,
    })).filter(d => d['Debtor Days'] != null || d['Working Capital Days'] != null);
    if (chartData.length === 0) return null;

    return (
        <div className="chart-container">
            <h3>Working Capital Efficiency</h3>
            <ResponsiveContainer width="100%" height={280}>
                <LineChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.1)" />
                    <XAxis dataKey="year" stroke="#64748b" fontSize={12} />
                    <YAxis stroke="#64748b" fontSize={12} unit=" d" />
                    <Tooltip contentStyle={{ background: '#1a1f2e', border: '1px solid rgba(148,163,184,0.1)', borderRadius: 8 }} />
                    <Legend />
                    <Line type="monotone" dataKey="Debtor Days" stroke="#6366f1" strokeWidth={2} dot={{ r: 4 }} />
                    <Line type="monotone" dataKey="Working Capital Days" stroke="#f59e0b" strokeWidth={2} dot={{ r: 4 }} />
                    <Line type="monotone" dataKey="CCC" stroke="#8b5cf6" strokeWidth={2} dot={{ r: 4 }} />
                </LineChart>
            </ResponsiveContainer>
        </div>
    );
}

// ── Analysis Report Panel ──────────────────────────────────────────────────

function AnalysisPanel({ report, company }) {
    if (!report) return (
        <div className="analysis-empty">
            <p className="text-muted">No analysis report available. Try refreshing the data.</p>
        </div>
    );

    const scores = report.scores || {};
    const radarData = [
        { metric: 'Quality', score: scores.quality || 50 },
        { metric: 'Growth', score: scores.growth || 50 },
        { metric: 'Earn. Quality', score: scores.earnings_quality || 50 },
        { metric: 'Fin. Strength', score: scores.financial_strength || 50 },
        { metric: 'Valuation', score: scores.valuation || 50 },
        { metric: 'Risk (Safety)', score: scores.risk || 50 },
    ];

    function zoneColor(zone) {
        if (zone === 'Safe') return '#22c55e';
        if (zone === 'Grey') return '#f59e0b';
        return '#ef4444';
    }

    function fScoreLabel(score) {
        if (score >= 7) return { label: 'Strong', color: '#22c55e' };
        if (score >= 4) return { label: 'Average', color: '#f59e0b' };
        return { label: 'Weak', color: '#ef4444' };
    }

    return (
        <div className="analysis-panel">
            {/* Verdict + Overall Score */}
            <div className="analysis-hero">
                <div className="analysis-score-section">
                    <ScoreGauge score={report.overall_score} size={160} label="Overall Score" />
                    <div className={`verdict-badge ${verdictClass(report.verdict)}`}>
                        {report.verdict === 'INVEST' && '🟢'}
                        {report.verdict === 'WATCH' && '🟡'}
                        {report.verdict === 'AVOID' && '🔴'}
                        {' '}{report.verdict}
                    </div>
                    <div className="confidence-tag">
                        Confidence: {report.confidence}
                    </div>
                    {report.expected_return != null && (
                        <div style={{ marginTop: 8, fontSize: 13, color: report.expected_return > 0 ? '#22c55e' : '#ef4444', fontWeight: 600 }}>
                            Expected 5Y Return: {report.expected_return > 0 ? '+' : ''}{report.expected_return}% CAGR
                        </div>
                    )}
                </div>
                <div className="analysis-summary-text">
                    <h3>Investment Summary</h3>
                    <p>{report.summary || 'Analysis summary is being generated...'}</p>
                    {report.time_horizon && (
                        <div className="time-horizon-tag">
                            {report.time_horizon}
                        </div>
                    )}
                    {report.margin_of_safety != null && (
                        <div style={{ marginTop: 10, fontSize: 13, color: 'var(--text-secondary)' }}>
                            Margin of Safety: <span style={{ fontWeight: 700, color: report.margin_of_safety > 0 ? '#22c55e' : '#ef4444' }}>{report.margin_of_safety > 0 ? '+' : ''}{report.margin_of_safety?.toFixed(1)}%</span>
                            {report.intrinsic_value && <span> | Intrinsic Value: ₹{fmt(report.intrinsic_value)}</span>}
                        </div>
                    )}
                </div>
            </div>

            {/* Score Breakdown — 6 Categories */}
            <div className="score-breakdown">
                <h3>Score Breakdown (6-Factor Model)</h3>
                <div className="score-grid">
                    <ScoreGauge score={scores.quality || 50} size={90} label="Quality" />
                    <ScoreGauge score={scores.growth || 50} size={90} label="Growth" />
                    <ScoreGauge score={scores.earnings_quality || 50} size={90} label="Earn. Quality" />
                    <ScoreGauge score={scores.financial_strength || 50} size={90} label="Fin. Strength" />
                    <ScoreGauge score={scores.valuation || 50} size={90} label="Valuation" />
                    <ScoreGauge score={scores.risk || 50} size={90} label="Risk" />
                </div>
            </div>

            {/* Forensic Indicators */}
            {(report.piotroski_score != null || report.altman_z_score != null || report.earnings_quality != null) && (
                <div className="score-breakdown" style={{ marginBottom: 20 }}>
                    <h3>Forensic Indicators</h3>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))', gap: 12 }}>
                        {report.piotroski_score != null && (() => {
                            const fs = fScoreLabel(report.piotroski_score);
                            return (
                                <div className="metric-card">
                                    <div className="label">Piotroski F-Score</div>
                                    <div className="value" style={{ color: fs.color }}>{report.piotroski_score}/9</div>
                                    <div style={{ fontSize: 11, color: fs.color, fontWeight: 600, marginTop: 4 }}>{fs.label}</div>
                                </div>
                            );
                        })()}
                        {report.altman_z_score != null && (
                            <div className="metric-card">
                                <div className="label">Altman Z-Score</div>
                                <div className="value">{report.altman_z_score}</div>
                                <div style={{
                                    display: 'inline-block', marginTop: 4, padding: '2px 10px', borderRadius: 12,
                                    fontSize: 11, fontWeight: 700,
                                    background: report.altman_zone === 'Safe' ? 'rgba(34,197,94,0.1)' : report.altman_zone === 'Grey' ? 'rgba(245,158,11,0.1)' : 'rgba(239,68,68,0.1)',
                                    color: zoneColor(report.altman_zone)
                                }}>
                                    {report.altman_zone} Zone
                                </div>
                            </div>
                        )}
                        {report.accrual_ratio != null && (
                            <div className="metric-card">
                                <div className="label">Accrual Ratio</div>
                                <div className="value" style={{ color: report.accrual_ratio < 0.05 ? '#22c55e' : report.accrual_ratio < 0.10 ? '#f59e0b' : '#ef4444' }}>
                                    {(report.accrual_ratio * 100).toFixed(2)}%
                                </div>
                                <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>
                                    {report.accrual_ratio < 0 ? 'Cash > Profit' : report.accrual_ratio < 0.05 ? 'Good' : report.accrual_ratio < 0.1 ? 'Watch' : 'Warning'}
                                </div>
                            </div>
                        )}
                        {report.ocf_to_net_profit != null && (
                            <div className="metric-card">
                                <div className="label">OCF / Net Profit</div>
                                <div className="value" style={{ color: report.ocf_to_net_profit >= 0.8 ? '#22c55e' : '#f59e0b' }}>
                                    {report.ocf_to_net_profit}x
                                </div>
                                <div style={{ fontSize: 11, color: 'var(--text-muted)', marginTop: 4 }}>
                                    {report.ocf_to_net_profit >= 1.0 ? 'Excellent' : report.ocf_to_net_profit >= 0.8 ? 'Good' : report.ocf_to_net_profit >= 0.5 ? 'Weak' : 'Poor'}
                                </div>
                            </div>
                        )}
                        {report.earnings_quality != null && (
                            <div className="metric-card">
                                <div className="label">Earnings Quality</div>
                                <div className="value" style={{ color: scoreColor(report.earnings_quality) }}>{report.earnings_quality}/100</div>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* Growth Data */}
            {report.growth_data && Object.keys(report.growth_data).length > 0 && (
                <div className="score-breakdown" style={{ marginBottom: 20 }}>
                    <h3>Growth Metrics (CAGR)</h3>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', gap: 12 }}>
                        {report.growth_data.revenue_cagr_5y != null && report.growth_data.revenue_cagr_5y !== 0 && (
                            <div className="metric-card">
                                <div className="label">Revenue 5Y</div>
                                <div className={`value ${valClass(report.growth_data.revenue_cagr_5y)}`}>{report.growth_data.revenue_cagr_5y}%</div>
                            </div>
                        )}
                        {report.growth_data.profit_cagr_5y != null && report.growth_data.profit_cagr_5y !== 0 && (
                            <div className="metric-card">
                                <div className="label">Profit 5Y</div>
                                <div className={`value ${valClass(report.growth_data.profit_cagr_5y)}`}>{report.growth_data.profit_cagr_5y}%</div>
                            </div>
                        )}
                        {report.growth_data.revenue_cagr_3y != null && report.growth_data.revenue_cagr_3y !== 0 && (
                            <div className="metric-card">
                                <div className="label">Revenue 3Y</div>
                                <div className={`value ${valClass(report.growth_data.revenue_cagr_3y)}`}>{report.growth_data.revenue_cagr_3y}%</div>
                            </div>
                        )}
                        {report.growth_data.profit_cagr_3y != null && report.growth_data.profit_cagr_3y !== 0 && (
                            <div className="metric-card">
                                <div className="label">Profit 3Y</div>
                                <div className={`value ${valClass(report.growth_data.profit_cagr_3y)}`}>{report.growth_data.profit_cagr_3y}%</div>
                            </div>
                        )}
                        {report.growth_data.roe_5y_avg != null && report.growth_data.roe_5y_avg !== 0 && (
                            <div className="metric-card">
                                <div className="label">ROE 5Y Avg</div>
                                <div className={`value ${valClass(report.growth_data.roe_5y_avg)}`}>{report.growth_data.roe_5y_avg}%</div>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* Radar Chart */}
            <div className="chart-container">
                <h3>Score Radar (6-Factor)</h3>
                <ResponsiveContainer width="100%" height={300}>
                    <RadarChart data={radarData}>
                        <PolarGrid stroke="rgba(148,163,184,0.2)" />
                        <PolarAngleAxis dataKey="metric" tick={{ fill: '#94a3b8', fontSize: 12 }} />
                        <PolarRadiusAxis angle={90} domain={[0, 100]} tick={false} axisLine={false} />
                        <Radar name="Score" dataKey="score" stroke="#6366f1" fill="#6366f1" fillOpacity={0.3} strokeWidth={2} />
                    </RadarChart>
                </ResponsiveContainer>
            </div>

            {/* Bull & Bear Cases */}
            <div className="bull-bear-row">
                {report.bull_case && (
                    <div className="case-card bull-card">
                        <h4>Bull Case</h4>
                        <p>{report.bull_case}</p>
                    </div>
                )}
                {report.bear_case && (
                    <div className="case-card bear-card">
                        <h4>Bear Case</h4>
                        <p>{report.bear_case}</p>
                    </div>
                )}
            </div>

            {/* Strengths & Weaknesses */}
            {(report.strengths?.length > 0 || report.weaknesses?.length > 0) && (
                <div className="pros-cons">
                    <div className="pros-card">
                        <h3>Strengths</h3>
                        <ul>{(report.strengths || []).map((p, i) => <li key={i}>{p}</li>)}</ul>
                    </div>
                    <div className="cons-card">
                        <h3>Weaknesses</h3>
                        <ul>{(report.weaknesses || []).map((c, i) => <li key={i}>{c}</li>)}</ul>
                    </div>
                </div>
            )}

            {/* Red Flags */}
            {report.red_flags?.length > 0 && (
                <div className="red-flags-section">
                    <h3>Red Flags ({report.red_flags.length})</h3>
                    <div className="red-flags-list">
                        {report.red_flags.map((rf, i) => (
                            <div key={i} className={`red-flag-item severity-${rf.severity?.toLowerCase()}`}>
                                <div className="rf-header">
                                    <span className={`severity-badge sev-${rf.severity?.toLowerCase()}`}>
                                        {rf.severity}
                                    </span>
                                    <span className="rf-title">{rf.title}</span>
                                </div>
                                <p className="rf-desc">{rf.description}</p>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* Key Risks */}
            {report.key_risks?.length > 0 && (
                <div className="key-risks-section">
                    <h3>Key Risks</h3>
                    <ul>
                        {report.key_risks.map((r, i) => <li key={i}>{r}</li>)}
                    </ul>
                </div>
            )}
        </div>
    );
}

// ── Report Download ────────────────────────────────────────────────────────

function downloadReport(company, report) {
    const scores = report?.scores || {};
    const html = `<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>${company.name} - Analysis Report</title>
<style>
body{font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;max-width:900px;margin:40px auto;padding:20px;color:#1e293b;background:#fff}
h1{color:#6366f1;border-bottom:3px solid #6366f1;padding-bottom:12px}
h2{color:#334155;margin-top:32px;border-bottom:1px solid #e2e8f0;padding-bottom:8px}
.verdict{display:inline-block;padding:8px 24px;border-radius:8px;font-weight:700;font-size:20px;color:#fff;
background:${report?.verdict === 'INVEST' ? '#22c55e' : report?.verdict === 'WATCH' ? '#f59e0b' : '#ef4444'}}
.score-row{display:flex;gap:24px;margin:16px 0;flex-wrap:wrap}
.score-box{background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:16px 24px;text-align:center;min-width:120px}
.score-box .num{font-size:32px;font-weight:700;color:#6366f1}
.score-box .lbl{font-size:13px;color:#64748b;margin-top:4px}
table{width:100%;border-collapse:collapse;margin:16px 0}
th,td{padding:10px 14px;border:1px solid #e2e8f0;text-align:left}
th{background:#f1f5f9;font-weight:600;color:#334155}
.green{color:#22c55e}.red{color:#ef4444}
.risk-item{padding:8px 12px;margin:6px 0;background:#fef2f2;border-left:4px solid #ef4444;border-radius:4px}
.strength-item{padding:8px 12px;margin:6px 0;background:#f0fdf4;border-left:4px solid #22c55e;border-radius:4px}
.footer{margin-top:40px;padding-top:16px;border-top:1px solid #e2e8f0;color:#94a3b8;font-size:12px;text-align:center}
@media print{body{margin:0;padding:15px}}
</style></head><body>
<h1>📊 ${company.name} — Investment Analysis Report</h1>
<p><strong>Symbol:</strong> ${company.symbol} ${company.industry ? '· ' + company.industry : ''}</p>
<p><strong>Generated:</strong> ${new Date().toLocaleDateString('en-IN', { dateStyle: 'long' })}</p>

<h2>Investment Verdict</h2>
<p><span class="verdict">${report?.verdict || 'N/A'}</span> &nbsp;
Confidence: <strong>${report?.confidence || 'N/A'}</strong> &nbsp;
Overall Score: <strong>${report?.overall_score?.toFixed(1) || 'N/A'}/100</strong></p>

<h2>Score Breakdown</h2>
<div class="score-row">
<div class="score-box"><div class="num">${scores.quality?.toFixed(0) || '—'}</div><div class="lbl">Quality</div></div>
<div class="score-box"><div class="num">${scores.growth?.toFixed(0) || '—'}</div><div class="lbl">Growth</div></div>
<div class="score-box"><div class="num">${scores.valuation?.toFixed(0) || '—'}</div><div class="lbl">Valuation</div></div>
<div class="score-box"><div class="num">${scores.risk?.toFixed(0) || '—'}</div><div class="lbl">Safety</div></div>
</div>

<h2>Summary</h2>
<p>${report?.summary || 'No summary available.'}</p>

${report?.time_horizon ? `<p><strong>⏱️ Suggested Horizon:</strong> ${report.time_horizon}</p>` : ''}

<h2>🐂 Bull Case</h2>
<p>${report?.bull_case || 'N/A'}</p>

<h2>🐻 Bear Case</h2>
<p>${report?.bear_case || 'N/A'}</p>

${report?.strengths?.length > 0 ? `<h2>✅ Strengths</h2>${report.strengths.map(s => `<div class="strength-item">${s}</div>`).join('')}` : ''}

${report?.weaknesses?.length > 0 ? `<h2>⚠️ Weaknesses</h2>${report.weaknesses.map(w => `<div class="risk-item">${w}</div>`).join('')}` : ''}

${report?.key_risks?.length > 0 ? `<h2>⚡ Key Risks</h2>${report.key_risks.map(r => `<div class="risk-item">${r}</div>`).join('')}` : ''}

<h2>Key Metrics</h2>
<table>
<tr><th>Metric</th><th>Value</th></tr>
<tr><td>Market Cap</td><td>₹${company.market_cap ? Number(company.market_cap).toLocaleString('en-IN') : '—'} Cr</td></tr>
<tr><td>Current Price</td><td>₹${company.current_price?.toFixed(2) || '—'}</td></tr>
<tr><td>P/E Ratio</td><td>${company.pe_ratio?.toFixed(1) || '—'}</td></tr>
<tr><td>ROCE</td><td>${company.roce?.toFixed(1) || '—'}%</td></tr>
<tr><td>ROE</td><td>${company.roe?.toFixed(1) || '—'}%</td></tr>
<tr><td>Book Value</td><td>₹${company.book_value?.toFixed(1) || '—'}</td></tr>
<tr><td>EPS</td><td>₹${company.eps?.toFixed(1) || '—'}</td></tr>
<tr><td>Dividend Yield</td><td>${company.dividend_yield?.toFixed(1) || '—'}%</td></tr>
</table>

<div class="footer">
<p>Generated by FinAI — AI-Powered Fundamental Analysis Platform</p>
<p>This report is for educational and research purposes only. Not financial advice.</p>
</div>
</body></html>`;

    const blob = new Blob([html], { type: 'text/html' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${company.symbol}_analysis_report.html`;
    a.click();
    URL.revokeObjectURL(url);
}

// ── Comparison Report Download ─────────────────────────────────────────────

function downloadComparisonReport(data) {
    if (!data) return;

    const html = `<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Company Comparison Report</title>
<style>
body{font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;max-width:1000px;margin:40px auto;padding:20px;color:#1e293b;background:#fff}
h1{color:#6366f1;border-bottom:3px solid #6366f1;padding-bottom:12px}
h2{color:#334155;margin-top:32px;border-bottom:1px solid #e2e8f0;padding-bottom:8px}
table{width:100%;border-collapse:collapse;margin:16px 0}
th,td{padding:10px 14px;border:1px solid #e2e8f0;text-align:left}
th{background:#f1f5f9;font-weight:600;color:#334155}
.best{background:#f0fdf4;color:#22c55e;font-weight:600}
.worst{background:#fef2f2;color:#ef4444}
.rank-card{display:inline-block;padding:12px 20px;margin:6px;border-radius:12px;background:#f8fafc;border:1px solid #e2e8f0}
.footer{margin-top:40px;padding-top:16px;border-top:1px solid #e2e8f0;color:#94a3b8;font-size:12px;text-align:center}
@media print{body{margin:0;padding:15px}}
</style></head><body>
<h1>⚖️ Company Comparison Report</h1>
<p><strong>Companies:</strong> ${data.companies.map(c => c.name).join(', ')}</p>
<p><strong>Generated:</strong> ${new Date().toLocaleDateString('en-IN', { dateStyle: 'long' })}</p>

${data.ranking?.length > 0 ? `<h2>🏆 Ranking</h2>
<p>${data.ranking.map((sym, i) => {
        const c = data.companies.find(x => x.symbol === sym);
        const sc = data.company_scores?.find(x => x.symbol === sym);
        return `<span class="rank-card"><strong>#${i + 1}</strong> ${c?.name || sym} (Score: ${sc?.overall_score?.toFixed(0) || '—'})</span>`;
    }).join(' ')}</p>` : ''}

<h2>Score Comparison</h2>
<table>
<tr><th>Company</th><th>Overall</th><th>Quality</th><th>Growth</th><th>Valuation</th><th>Safety</th><th>Verdict</th></tr>
${(data.company_scores || []).map(cs => `<tr>
<td><strong>${cs.name}</strong></td>
<td>${cs.overall_score?.toFixed(0) || '—'}</td>
<td>${cs.scores?.quality?.toFixed(0) || '—'}</td>
<td>${cs.scores?.growth?.toFixed(0) || '—'}</td>
<td>${cs.scores?.valuation?.toFixed(0) || '—'}</td>
<td>${cs.scores?.risk?.toFixed(0) || '—'}</td>
<td>${cs.verdict || '—'}</td>
</tr>`).join('')}
</table>

<h2>Metric Comparison</h2>
<table>
<tr><th>Metric</th>${data.companies.map(c => `<th>${c.name}</th>`).join('')}</tr>
${data.metrics.map(m => `<tr>
<td>${m.metric_name}</td>
${data.companies.map(c => {
        const val = m.values[c.symbol];
        const isBest = m.best_symbol === c.symbol;
        const isWorst = m.worst_symbol === c.symbol;
        return `<td class="${isBest ? 'best' : isWorst ? 'worst' : ''}">${val != null ? Number(val).toLocaleString('en-IN', { maximumFractionDigits: 1 }) : '—'}</td>`;
    }).join('')}
</tr>`).join('')}
</table>

<h2>Summary</h2>
<p>${data.summary || 'No summary available.'}</p>

<div class="footer">
<p>Generated by FinAI — AI-Powered Fundamental Analysis Platform</p>
<p>This report is for educational and research purposes only. Not financial advice.</p>
</div>
</body></html>`;

    const blob = new Blob([html], { type: 'text/html' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `comparison_report_${data.companies.map(c => c.symbol).join('_')}.html`;
    a.click();
    URL.revokeObjectURL(url);
}

// ── Company Detail Page ────────────────────────────────────────────────────

function CompanyPage({ compareList, setCompareList }) {
    const { symbol } = useParams();
    const navigate = useNavigate();
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [activeTab, setActiveTab] = useState('analysis');
    const [refreshing, setRefreshing] = useState(false);

    useEffect(() => {
        setLoading(true);
        setError(null);
        getFullAnalysis(symbol)
            .then(res => setData(res))
            .catch(err => setError(err.message))
            .finally(() => setLoading(false));
    }, [symbol]);

    const handleRefresh = async () => {
        setRefreshing(true);
        try {
            await refreshCompanyData(symbol);
            const res = await getFullAnalysis(symbol);
            setData(res);
        } catch (e) {
            console.error('Refresh failed:', e);
        }
        setRefreshing(false);
    };

    const addToCompare = () => {
        if (!compareList.includes(symbol) && compareList.length < 5) {
            setCompareList([...compareList, symbol]);
        }
    };

    if (loading) return (
        <div className="loading-container">
            <div className="spinner" />
            <p className="loading-text">Analyzing {symbol}...</p>
            <p className="text-muted" style={{ fontSize: 12 }}>Fetching financial data and computing analysis</p>
        </div>
    );

    if (error) return (
        <div className="error-container">
            <div className="error-icon">⚠️</div>
            <h3>Could not load {symbol}</h3>
            <p>{error}</p>
            <button className="btn btn-primary" onClick={() => navigate('/')}>Go Home</button>
        </div>
    );

    if (!data) return null;
    const { company, income_statements, balance_sheets, cash_flows, quarterly_results, ratios, shareholdings, peers, report, documents } = data;

    const metrics = [
        { label: 'Market Cap', value: company.market_cap ? fmtCr(company.market_cap) : '—' },
        { label: 'P/E Ratio', value: company.pe_ratio != null ? fmt(company.pe_ratio) : '—' },
        { label: 'Book Value', value: company.book_value != null ? '₹' + fmt(company.book_value) : '—' },
        { label: 'Dividend Yield', value: company.dividend_yield != null ? fmt(company.dividend_yield) + '%' : '—' },
        { label: 'ROCE', value: company.roce != null ? fmt(company.roce) + '%' : '—', positive: company.roce > 15 },
        { label: 'ROE', value: company.roe != null ? fmt(company.roe) + '%' : '—', positive: company.roe > 15 },
        { label: 'EPS', value: company.eps != null ? '₹' + fmt(company.eps) : '—' },
        { label: 'Face Value', value: company.face_value != null ? '₹' + fmt(company.face_value, 2) : '—' },
    ];

    const tabs = [
        { id: 'analysis', label: '🎯 Analysis' },
        { id: 'quarterly', label: 'Quarterly' },
        { id: 'pnl', label: 'Profit & Loss' },
        { id: 'balance', label: 'Balance Sheet' },
        { id: 'cashflow', label: 'Cash Flow' },
        { id: 'ratios', label: 'Ratios' },
        { id: 'shareholding', label: 'Shareholding' },
        { id: 'peers', label: 'Peers' },
        { id: 'documents', label: '📄 Documents' },
    ];

    return (
        <div>
            {/* Company Header */}
            <div className="company-header">
                <div className="company-header-top">
                    <div className="company-title">
                        <h2>{company.name}</h2>
                        <p className="slug">
                            {company.symbol}
                            {company.industry && ` · ${company.industry}`}
                        </p>
                    </div>
                    <div className="header-actions">
                        {report && (
                            <div className={`header-verdict ${verdictClass(report.verdict)}`}>
                                {report.verdict} ({report.overall_score?.toFixed(0)}/100)
                            </div>
                        )}
                        <button className="btn btn-secondary" onClick={addToCompare}>
                            ⚖️ Compare
                        </button>
                        <button className="btn btn-secondary" onClick={handleRefresh} disabled={refreshing}>
                            {refreshing ? '⏳' : '🔄'} Refresh
                        </button>
                        {report && (
                            <button className="btn btn-primary" onClick={() => downloadReport(company, report)}>
                                📥 Download Report
                            </button>
                        )}
                    </div>
                </div>

                {company.current_price != null && (
                    <div className="price-display">
                        <span className="price">₹{fmt(company.current_price, 2)}</span>
                        {company.high_low && <span className="text-muted" style={{ marginLeft: 12, fontSize: 13 }}>52W: {company.high_low}</span>}
                    </div>
                )}
            </div>

            {/* Key Metrics Grid */}
            <div className="metrics-grid">
                {metrics.map((m, i) => (
                    <div key={i} className="metric-card">
                        <div className="label">{m.label}</div>
                        <div className={`value ${m.positive ? 'positive' : ''}`}>{m.value}</div>
                    </div>
                ))}
            </div>

            {/* About */}
            {company.business_description && (
                <div className="about-section">
                    <h3>About {company.name}</h3>
                    <p>{company.business_description}</p>
                </div>
            )}

            {/* Pros & Cons from Screener */}
            {(company.pros?.length > 0 || company.cons?.length > 0) && (
                <div className="pros-cons">
                    {company.pros?.length > 0 && (
                        <div className="pros-card">
                            <h3>Strengths (Source)</h3>
                            <ul>{company.pros.map((p, i) => <li key={i}>{p}</li>)}</ul>
                        </div>
                    )}
                    {company.cons?.length > 0 && (
                        <div className="cons-card">
                            <h3>Concerns (Source)</h3>
                            <ul>{company.cons.map((c, i) => <li key={i}>{c}</li>)}</ul>
                        </div>
                    )}
                </div>
            )}

            {/* Charts Row — Revenue, Margins, EPS */}
            <div className="charts-row">
                <RevenueChart data={income_statements} />
                <ProfitMarginChart data={income_statements} />
            </div>

            {/* Charts Row — EPS & Cash Flow overview */}
            <div className="charts-row">
                <EPSTrendChart data={income_statements} />
                <CashFlowChart data={cash_flows} />
            </div>

            {/* Charts Row — D/E and Shareholding */}
            <div className="charts-row">
                <DebtEquityChart balanceSheets={balance_sheets} />
                <ShareholdingChart data={shareholdings} />
            </div>

            {/* Tabs */}
            <div className="tabs">
                {tabs.map(t => (
                    <button key={t.id}
                        className={`tab ${activeTab === t.id ? 'active' : ''}`}
                        onClick={() => setActiveTab(t.id)}>
                        {t.label}
                    </button>
                ))}
            </div>

            {/* Tab Content */}
            {activeTab === 'analysis' && <AnalysisPanel report={report} company={company} />}

            {activeTab === 'quarterly' && (
                <>
                    <QuarterlyChart data={quarterly_results} />
                    <FinancialTable
                        data={quarterly_results}
                        columns={['sales', 'expenses', 'operating_profit', 'opm_percent', 'other_income', 'interest', 'depreciation', 'pbt', 'tax_percent', 'net_profit', 'eps']}
                        title="Quarter"
                    />
                </>
            )}

            {activeTab === 'pnl' && (
                <>
                    <div className="charts-row">
                        <RevenueChart data={income_statements} />
                        <EPSTrendChart data={income_statements} />
                    </div>
                    <FinancialTable
                        data={income_statements}
                        columns={['revenue', 'operating_profit', 'opm_percent', 'other_income', 'interest', 'depreciation', 'pbt', 'tax_percent', 'net_profit', 'eps', 'dividend_payout']}
                        title="Year"
                    />
                </>
            )}

            {activeTab === 'balance' && (
                <>
                    <div className="charts-row">
                        <BalanceSheetChart data={balance_sheets} />
                        <DebtEquityChart balanceSheets={balance_sheets} />
                    </div>
                    <FinancialTable
                        data={balance_sheets}
                        columns={['equity_capital', 'reserves', 'borrowings', 'other_liabilities', 'total_liabilities', 'fixed_assets', 'cwip', 'investments', 'other_assets', 'total_assets']}
                        title="Year"
                    />
                </>
            )}

            {activeTab === 'cashflow' && (
                <>
                    <CashFlowChart data={cash_flows} />
                    <FinancialTable
                        data={cash_flows}
                        columns={['operating_cash_flow', 'investing_cash_flow', 'financing_cash_flow', 'net_cash_flow']}
                        title="Year"
                    />
                </>
            )}

            {activeTab === 'ratios' && (
                <>
                    <div className="charts-row">
                        <ROCETrendChart ratios={ratios} company={company} />
                        <WorkingCapitalChart data={ratios} />
                    </div>
                    <FinancialTable
                        data={ratios}
                        columns={['debtor_days', 'inventory_days', 'days_payable', 'cash_conversion_cycle', 'working_capital_days', 'roce_percent']}
                        title="Year"
                    />
                </>
            )}

            {activeTab === 'shareholding' && (
                <>
                    <ShareholdingChart data={shareholdings} />
                    <FinancialTable
                        data={shareholdings}
                        columns={['promoters', 'fiis', 'diis', 'government', 'public']}
                        title="Quarter"
                    />
                </>
            )}

            {activeTab === 'peers' && peers && peers.length > 0 && (
                <div className="peer-table-wrapper">
                    <table className="peer-table">
                        <thead>
                            <tr>
                                <th>#</th>
                                <th>Name</th>
                                <th>CMP Rs.</th>
                                <th>P/E</th>
                                <th>Mar Cap Cr.</th>
                                <th>Div Yld %</th>
                                <th>ROCE %</th>
                                <th>Qtr Profit Cr.</th>
                                <th>Qtr Sales Cr.</th>
                            </tr>
                        </thead>
                        <tbody>
                            {peers.map((p, i) => (
                                <tr key={i}>
                                    <td>{i + 1}</td>
                                    <td className="peer-name" onClick={() => p.slug && navigate(`/company/${p.slug}`)}>{p.name || '—'}</td>
                                    <td>{p.cmp || '—'}</td>
                                    <td>{p.pe || '—'}</td>
                                    <td>{p.mar_cap || '—'}</td>
                                    <td>{p.div_yld || '—'}</td>
                                    <td>{p.roce || '—'}</td>
                                    <td>{p.np_qtr || '—'}</td>
                                    <td>{p.sales_qtr || '—'}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            {/* Documents Tab */}
            {activeTab === 'documents' && (
                <div className="documents-section">
                    {/* Announcements */}
                    {documents?.announcements?.length > 0 && (
                        <div className="doc-category">
                            <h3>📢 Announcements</h3>
                            <div className="doc-list">
                                {documents.announcements.map((a, i) => (
                                    <div key={i} className="doc-item announcement-item">
                                        {a.date && <span className="doc-date">{a.date}</span>}
                                        <div className="doc-content">
                                            {a.url ? (
                                                <a href={a.url} target="_blank" rel="noopener noreferrer" className="doc-title">{a.title}</a>
                                            ) : (
                                                <span className="doc-title">{a.title}</span>
                                            )}
                                            {a.description && <p className="doc-desc">{a.description}</p>}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Annual Reports */}
                    {documents?.annual_reports?.length > 0 && (
                        <div className="doc-category">
                            <h3>📊 Annual Reports</h3>
                            <div className="doc-grid">
                                {documents.annual_reports.map((r, i) => (
                                    <div key={i} className="doc-card annual-report-card">
                                        <div className="doc-card-year">{r.year || '—'}</div>
                                        <div className="doc-card-title">{r.title || `FY ${r.year}`}</div>
                                        {r.source && <span className="doc-source-badge">{r.source}</span>}
                                        {r.url && (
                                            <a href={r.url} target="_blank" rel="noopener noreferrer" className="btn btn-sm">
                                                📥 Download
                                            </a>
                                        )}
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Credit Ratings */}
                    {documents?.credit_ratings?.length > 0 && (
                        <div className="doc-category">
                            <h3>⭐ Credit Ratings</h3>
                            <div className="doc-list">
                                {documents.credit_ratings.map((r, i) => (
                                    <div key={i} className="doc-item rating-item">
                                        {r.date && <span className="doc-date">{r.date}</span>}
                                        <div className="doc-content">
                                            {r.url ? (
                                                <a href={r.url} target="_blank" rel="noopener noreferrer" className="doc-title">{r.title}</a>
                                            ) : (
                                                <span className="doc-title">{r.title}</span>
                                            )}
                                            {r.agency && <span className="doc-agency-badge">{r.agency}</span>}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Concalls */}
                    {documents?.concalls?.length > 0 && (
                        <div className="doc-category">
                            <h3>🎙️ Conference Calls</h3>
                            <div className="doc-grid">
                                {documents.concalls.map((c, i) => (
                                    <div key={i} className="doc-card concall-card">
                                        <div className="doc-card-period">{c.period || c.title || '—'}</div>
                                        <div className="concall-links">
                                            {c.transcript_url && <a href={c.transcript_url} target="_blank" rel="noopener noreferrer" className="concall-link">📜 Transcript</a>}
                                            {c.summary_url && <a href={c.summary_url} target="_blank" rel="noopener noreferrer" className="concall-link">🤖 AI Summary</a>}
                                            {c.ppt_url && <a href={c.ppt_url} target="_blank" rel="noopener noreferrer" className="concall-link">📊 PPT</a>}
                                            {c.recording_url && <a href={c.recording_url} target="_blank" rel="noopener noreferrer" className="concall-link">🎧 Recording</a>}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {(!documents || (
                        !documents.announcements?.length &&
                        !documents.annual_reports?.length &&
                        !documents.credit_ratings?.length &&
                        !documents.concalls?.length
                    )) && (
                            <p className="text-muted" style={{ padding: 40, textAlign: 'center' }}>
                                No documents available for this company. Try refreshing the data.
                            </p>
                        )}
                </div>
            )}
        </div>
    );
}

// ── Comparison Page ────────────────────────────────────────────────────────

function ComparisonPage({ compareList, setCompareList }) {
    const navigate = useNavigate();
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    const addToCompare = (sym) => {
        if (!compareList.includes(sym) && compareList.length < 5) {
            setCompareList([...compareList, sym]);
        }
    };

    useEffect(() => {
        if (compareList.length < 2) {
            setLoading(false);
            return;
        }
        setLoading(true);
        setError(null);
        compareCompanies(compareList)
            .then(res => setData(res))
            .catch(err => setError(err.message))
            .finally(() => setLoading(false));
    }, [compareList]);

    const removeCompany = (sym) => {
        setCompareList(compareList.filter(s => s !== sym));
    };

    if (compareList.length < 2) return (
        <div className="comparison-setup">
            <div className="setup-hero">
                <h2>⚖️ Compare Companies</h2>
                <p>Add at least 2 companies to start a side-by-side comparison with scored analysis.</p>
                <SearchBar
                    large
                    onSelect={sym => addToCompare(sym)}
                    onCompare={sym => addToCompare(sym)}
                    placeholder="Search companies to compare..."
                />
                {compareList.length > 0 && (
                    <div className="compare-chips-row" style={{ marginTop: 16 }}>
                        {compareList.map(sym => (
                            <div key={sym} className="company-chip">
                                <span>{sym}</span>
                                <button className="chip-remove" onClick={() => removeCompany(sym)}>×</button>
                            </div>
                        ))}
                        <span className="text-muted" style={{ fontSize: 13, alignSelf: 'center' }}>
                            Add {2 - compareList.length} more
                        </span>
                    </div>
                )}
            </div>
        </div>
    );

    if (loading) return (
        <div className="loading-container">
            <div className="spinner" />
            <p className="loading-text">Comparing {compareList.join(', ')}...</p>
            <p className="text-muted" style={{ fontSize: 12 }}>Computing scores and analysis for each company</p>
        </div>
    );

    if (error || !data) return (
        <div className="error-container">
            <div className="error-icon">⚠️</div>
            <h3>Comparison failed</h3>
            <p>{error || 'Unknown error'}</p>
            <button className="btn btn-primary" onClick={() => navigate('/')}>Go Home</button>
        </div>
    );

    // Build radar data for comparison
    const radarData = ['Quality', 'Growth', 'Valuation', 'Safety'].map(metric => {
        const point = { metric };
        (data.company_scores || []).forEach(cs => {
            const key = metric === 'Safety' ? 'risk' : metric.toLowerCase();
            point[cs.symbol] = cs.scores?.[key] || 50;
        });
        return point;
    });

    return (
        <div>
            <div className="comparison-header">
                <div className="comparison-header-top">
                    <h2>⚖️ Company Comparison</h2>
                    <div className="comparison-actions">
                        <button className="btn btn-primary" onClick={() => downloadComparisonReport(data)}>
                            📥 Download Report
                        </button>
                    </div>
                </div>
                <div className="company-chips">
                    {compareList.map(sym => (
                        <div key={sym} className="company-chip">
                            <span>{sym}</span>
                            <button className="chip-remove" onClick={() => removeCompany(sym)}>×</button>
                        </div>
                    ))}
                    {compareList.length < 5 && (
                        <SearchBar
                            onSelect={sym => addToCompare(sym)}
                            onCompare={sym => addToCompare(sym)}
                            placeholder="Add company..."
                        />
                    )}
                </div>
            </div>

            {/* Ranking */}
            {data.ranking?.length > 0 && (
                <div className="ranking-section">
                    <h3>🏆 Overall Ranking</h3>
                    <div className="ranking-cards">
                        {data.ranking.map((sym, i) => {
                            const cs = data.company_scores?.find(x => x.symbol === sym);
                            const c = data.companies?.find(x => x.symbol === sym);
                            return (
                                <div key={sym} className={`ranking-card rank-${i + 1}`}>
                                    <div className="rank-number">#{i + 1}</div>
                                    <div className="rank-info">
                                        <div className="rank-name">{c?.name || sym}</div>
                                        <div className="rank-score">
                                            Score: <strong>{cs?.overall_score?.toFixed(0) || '—'}</strong>/100
                                        </div>
                                        <div className={`mini-verdict ${verdictClass(cs?.verdict)}`}>
                                            {cs?.verdict || 'N/A'}
                                        </div>
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            )}

            {/* Score Comparison Cards */}
            {data.company_scores?.length > 0 && (
                <div className="score-comparison-grid">
                    {data.company_scores.map((cs, i) => (
                        <div key={cs.symbol} className="score-comparison-card">
                            <h4>{cs.name}</h4>
                            <ScoreGauge score={cs.overall_score} size={100} label={cs.verdict} />
                            <div className="mini-scores">
                                <div><span>Quality</span><span>{cs.scores?.quality?.toFixed(0) || '—'}</span></div>
                                <div><span>Growth</span><span>{cs.scores?.growth?.toFixed(0) || '—'}</span></div>
                                <div><span>Valuation</span><span>{cs.scores?.valuation?.toFixed(0) || '—'}</span></div>
                                <div><span>Safety</span><span>{cs.scores?.risk?.toFixed(0) || '—'}</span></div>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {/* Radar Chart Comparison */}
            {radarData.length > 0 && data.company_scores?.length > 0 && (
                <div className="chart-container">
                    <h3>Score Radar Comparison</h3>
                    <ResponsiveContainer width="100%" height={350}>
                        <RadarChart data={radarData}>
                            <PolarGrid stroke="rgba(148,163,184,0.2)" />
                            <PolarAngleAxis dataKey="metric" tick={{ fill: '#94a3b8', fontSize: 13 }} />
                            <PolarRadiusAxis angle={90} domain={[0, 100]} tick={false} axisLine={false} />
                            {data.company_scores.map((cs, i) => (
                                <Radar key={cs.symbol} name={cs.symbol} dataKey={cs.symbol}
                                    stroke={CHART_COLORS[i % CHART_COLORS.length]}
                                    fill={CHART_COLORS[i % CHART_COLORS.length]}
                                    fillOpacity={0.15} strokeWidth={2} />
                            ))}
                            <Legend />
                        </RadarChart>
                    </ResponsiveContainer>
                </div>
            )}

            {/* Metrics Table */}
            <div className="comparison-table-wrapper">
                <h3>📊 Detailed Metrics</h3>
                <table className="comparison-table">
                    <thead>
                        <tr>
                            <th>Metric</th>
                            {data.companies.map(c => <th key={c.symbol}>{c.name || c.symbol}</th>)}
                        </tr>
                    </thead>
                    <tbody>
                        {data.metrics.map((m, i) => (
                            <tr key={i}>
                                <td>{m.metric_name}</td>
                                {data.companies.map(c => {
                                    const val = m.values[c.symbol];
                                    const isBest = m.best_symbol === c.symbol;
                                    const isWorst = m.worst_symbol === c.symbol;
                                    return (
                                        <td key={c.symbol} className={isBest ? 'best' : isWorst ? 'worst' : ''}>
                                            {val != null ? fmt(val) : '—'}
                                        </td>
                                    );
                                })}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            {data.summary && (
                <div className="about-section" style={{ marginTop: 24 }}>
                    <h3>📝 Comparison Summary</h3>
                    <p>{data.summary}</p>
                </div>
            )}
        </div>
    );
}

// ── App Root ───────────────────────────────────────────────────────────────

function AppContent() {
    const [compareList, setCompareList] = useState([]);
    const navigate = useNavigate();

    return (
        <div className="app-container">
            <Navbar
                compareList={compareList}
                onCompareNavigate={() => navigate('/compare')}
            />
            <div className="main-content">
                <Routes>
                    <Route path="/" element={<HomePage compareList={compareList} setCompareList={setCompareList} />} />
                    <Route path="/company/:symbol" element={
                        <CompanyPage compareList={compareList} setCompareList={setCompareList} />
                    } />
                    <Route path="/compare" element={
                        <ComparisonPage compareList={compareList} setCompareList={setCompareList} />
                    } />
                </Routes>
            </div>
        </div>
    );
}

export default function App() {
    return (
        <BrowserRouter>
            <AppContent />
        </BrowserRouter>
    );
}
