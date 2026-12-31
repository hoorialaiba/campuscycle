import { createRoot } from 'react-dom/client'
import { BrowserRouter, NavLink, Route, Routes } from 'react-router-dom'
import { FilterProvider } from './filters.jsx'
import Overview from './pages/Overview.jsx'
import Records from './pages/Records.jsx'
import Predict from './pages/Predict.jsx'
import Model from './pages/Model.jsx'
import Assistant from './pages/Assistant.jsx'
import './styles.css'

const PAGES = [
  ['/', 'Overview', Overview],
  ['/records', 'Records', Records],
  ['/predict', 'Predict and simulate', Predict],
  ['/model', 'Model performance', Model],
  ['/assistant', 'Assistant', Assistant],
]

createRoot(document.getElementById('root')).render(
  <BrowserRouter>
    <FilterProvider>
      <header>
        <strong>CampusCycle</strong>
        <nav>{PAGES.map(([path, label]) => <NavLink key={path} to={path} end>{label}</NavLink>)}</nav>
      </header>
      <main>
        <Routes>
          {PAGES.map(([path, , Page]) => <Route key={path} path={path} element={<Page />} />)}
        </Routes>
      </main>
    </FilterProvider>
  </BrowserRouter>,
)
