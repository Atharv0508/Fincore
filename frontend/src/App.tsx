import { Navigate, Route, Routes } from 'react-router-dom'

import { RequireAuth } from './auth/RequireAuth'
import Layout from './components/Layout'
import Audit from './pages/Audit'
import Chat from './pages/Chat'
import Dashboard from './pages/Dashboard'
import Invoices from './pages/Invoices'
import Login from './pages/Login'
import NewConnection from './pages/NewConnection'
import Payments from './pages/Payments'
import Proposals from './pages/Proposals'
import RootRedirect from './pages/RootRedirect'
import Review from './pages/Review'
import Landing from './pages/Landing'
import VerifyEmail from './pages/VerifyEmail'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login key="login" mode="login" />} />
        <Route path="/signup" element={<Login key="signup" mode="signup" />} />
      <Route path="/verify-email" element={<VerifyEmail />} />
      <Route element={<RequireAuth />}>
        <Route path="/app" element={<RootRedirect />} />
        <Route path="/connections/new" element={<NewConnection />} />
        <Route path="/c/:connectionId" element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="invoices" element={<Invoices />} />
          <Route path="payments" element={<Payments />} />
          <Route path="review" element={<Review />} />
          <Route path="proposals" element={<Proposals />} />
          <Route path="chat" element={<Chat />} />
          <Route path="audit" element={<Audit />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}