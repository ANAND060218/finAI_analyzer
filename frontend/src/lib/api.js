/**
 * FinAI — API Client
 * Handles all backend API communication
 */

const API_BASE = 'http://localhost:8000';

export async function searchCompanies(query) {
    const res = await fetch(`${API_BASE}/companies/search?q=${encodeURIComponent(query)}`);
    if (!res.ok) throw new Error('Search failed');
    return res.json();
}

export async function getCompanyDetails(symbol) {
    const res = await fetch(`${API_BASE}/companies/${encodeURIComponent(symbol)}`);
    if (!res.ok) throw new Error(`Company ${symbol} not found`);
    return res.json();
}

export async function getFullAnalysis(symbol) {
    const res = await fetch(`${API_BASE}/analysis/${encodeURIComponent(symbol)}`);
    if (!res.ok) throw new Error(`Analysis failed for ${symbol}`);
    return res.json();
}

export async function compareCompanies(symbols) {
    const res = await fetch(`${API_BASE}/comparison?symbols=${symbols.join(',')}`);
    if (!res.ok) throw new Error('Comparison failed');
    return res.json();
}

export async function refreshCompanyData(symbol) {
    const res = await fetch(`${API_BASE}/companies/${encodeURIComponent(symbol)}/refresh`, {
        method: 'POST',
    });
    if (!res.ok) throw new Error('Refresh failed');
    return res.json();
}
