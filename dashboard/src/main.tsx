import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import AdminApp from './AdminApp';
import App from './App';
import './index.css';

const root = document.getElementById('root');
if (!root) throw new Error('Missing #root element');

const path = window.location.pathname.replace(/\/+$/, '');

createRoot(root).render(
  <StrictMode>{path === '/admin' ? <AdminApp /> : <App />}</StrictMode>,
);
