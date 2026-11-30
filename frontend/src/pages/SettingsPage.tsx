import React, { useEffect, useState } from 'react';
import { User, Building2, Shield, History, Sun, Moon } from 'lucide-react';
import { useAuth } from '@/hooks/useAuth';
import { useTheme } from '@/hooks/useTheme';
import { apiFetch } from '@/services/api';
import { Badge, Button, Card, Input, PageHeader, Select, useToast } from '@/components/ui/Primitives';

interface AuditItem {
  id: number;
  actor_email: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  details: string | null;
  created_at: string;
}

interface TeamUser {
  id: number;
  email: string;
  full_name: string;
  role: string;
  job_title: string;
  is_active: boolean;
}

export const SettingsPage: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const { toast } = useToast();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [jobTitle, setJobTitle] = useState(user?.job_title || '');
  const [phone, setPhone] = useState(user?.phone || '');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');

  const [orgName, setOrgName] = useState(user?.organization_name || '');
  const [serviceTarget, setServiceTarget] = useState('0.95');
  const [auditLogs, setAuditLogs] = useState<AuditItem[]>([]);
  const [teamUsers, setTeamUsers] = useState<TeamUser[]>([]);

  useEffect(() => {
    apiFetch<AuditItem[]>('/auth/audit-logs').then(setAuditLogs).catch(() => {});
    if (user?.role === 'admin' || user?.role === 'manager') {
      apiFetch<TeamUser[]>('/auth/users').then(setTeamUsers).catch(() => {});
    }
  }, [user?.role]);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/auth/profile', {
        method: 'PUT',
        body: JSON.stringify({
          full_name: fullName,
          job_title: jobTitle,
          phone,
          ...(newPassword ? { current_password: currentPassword, new_password: newPassword } : {}),
        }),
      });
      await refreshUser();
      setCurrentPassword('');
      setNewPassword('');
      toast('Profile settings saved', 'success');
    } catch (err: any) {
      toast(err?.message || 'Failed to update profile', 'error');
    }
  };

  const handleSaveOrg = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/auth/organizations/current', {
        method: 'PUT',
        body: JSON.stringify({
          name: orgName,
          service_level_target: Number(serviceTarget),
        }),
      });
      await refreshUser();
      toast('Organization policy updated', 'success');
    } catch (err: any) {
      toast(err?.message || 'Could not update organization', 'error');
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Settings & User Profile"
        description="Account security, organization SLA targets, theme preferences, and audit trail"
        actions={
          <Button variant="secondary" size="sm" onClick={toggleTheme}>
            {theme === 'dark' ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            Theme: {theme === 'dark' ? 'Dark Navy' : 'Light Slate'}
          </Button>
        }
      />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="p-4">
          <div className="mb-3 flex items-center gap-2 border-b border-nexus-border pb-2.5">
            <User className="h-4 w-4 text-blue-400" />
            <h2 className="text-sm font-semibold">User Profile & Password</h2>
          </div>
          <form onSubmit={handleSaveProfile} className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs text-nexus-muted">Full Name</label>
                <Input required value={fullName} onChange={(e) => setFullName(e.target.value)} />
              </div>
              <div>
                <label className="mb-1 block text-xs text-nexus-muted">Job Title</label>
                <Input required value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs text-nexus-muted">Email (Read-Only)</label>
                <Input disabled value={user?.email || ''} />
              </div>
              <div>
                <label className="mb-1 block text-xs text-nexus-muted">Phone</label>
                <Input value={phone} onChange={(e) => setPhone(e.target.value)} />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3 border-t border-nexus-border pt-3">
              <div>
                <label className="mb-1 block text-xs text-nexus-muted">Current Password (Optional)</label>
                <Input type="password" value={currentPassword} onChange={(e) => setCurrentPassword(e.target.value)} />
              </div>
              <div>
                <label className="mb-1 block text-xs text-nexus-muted">New Password</label>
                <Input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
              </div>
            </div>
            <div className="flex justify-end">
              <Button type="submit" size="sm">Save Profile</Button>
            </div>
          </form>
        </Card>

        <Card className="p-4 space-y-4">
          <div className="flex items-center gap-2 border-b border-nexus-border pb-2.5">
            <Building2 className="h-4 w-4 text-teal-400" />
            <h2 className="text-sm font-semibold">Organization & Service Level Policy</h2>
          </div>
          <form onSubmit={handleSaveOrg} className="space-y-3">
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Organization Name</label>
              <Input value={orgName} onChange={(e) => setOrgName(e.target.value)} />
            </div>
            <div>
              <label className="mb-1 block text-xs text-nexus-muted">Target Service Level (Safety Stock Z-Factor)</label>
              <Select value={serviceTarget} onChange={(e) => setServiceTarget(e.target.value)}>
                <option value="0.90">90% Service Level (Z = 1.28)</option>
                <option value="0.95">95% Service Level (Z = 1.65)</option>
                <option value="0.99">99% Service Level (Z = 2.33)</option>
              </Select>
            </div>
            <div className="flex justify-end">
              <Button type="submit" variant="secondary" size="sm" disabled={user?.role === 'analyst' || user?.role === 'viewer'}>
                Update Organization
              </Button>
            </div>
          </form>

          {teamUsers.length > 0 && (
            <div className="border-t border-nexus-border pt-3">
              <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold">
                <Shield className="h-3.5 w-3.5 text-blue-400" /> Authorized Team Members
              </div>
              <div className="divide-y divide-nexus-border rounded-md border border-nexus-border">
                {teamUsers.map((tu) => (
                  <div key={tu.id} className="flex items-center justify-between px-3 py-2 text-xs">
                    <div>
                      <span className="font-medium">{tu.full_name}</span>
                      <span className="ml-2 text-[11px] text-nexus-muted">{tu.email}</span>
                    </div>
                    <Badge tone="blue" className="capitalize">{tu.role}</Badge>
                  </div>
                ))}
              </div>
            </div>
          )}
        </Card>
      </div>

      <Card className="overflow-hidden">
        <div className="flex items-center gap-2 border-b border-nexus-border px-4 py-3">
          <History className="h-4 w-4 text-blue-400" />
          <h2 className="text-sm font-semibold">Recent Security & Operations Audit Log</h2>
        </div>
        <div className="max-h-64 overflow-y-auto">
          <table className="w-full text-left text-xs tabular-nums">
            <thead className="sticky top-0 border-b border-nexus-border bg-nexus-card text-[11px] uppercase tracking-wider text-nexus-muted">
              <tr>
                <th className="px-4 py-2 font-medium">Action</th>
                <th className="px-3 py-2 font-medium">Actor</th>
                <th className="px-3 py-2 font-medium">Entity</th>
                <th className="px-3 py-2 font-medium">Details</th>
                <th className="px-4 py-2 font-medium text-right">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-nexus-border">
              {auditLogs.map((log) => (
                <tr key={log.id} className="hover:bg-nexus-elevated/35">
                  <td className="px-4 py-2 font-mono text-[11px] text-blue-500 dark:text-blue-400">{log.action}</td>
                  <td className="px-3 py-2 text-nexus-muted">{log.actor_email}</td>
                  <td className="px-3 py-2">{log.entity_type} {log.entity_id ? `#${log.entity_id}` : ''}</td>
                  <td className="px-3 py-2 text-nexus-muted">{log.details || '-'}</td>
                  <td className="px-4 py-2 text-right font-mono text-[11px] text-nexus-muted">
                    {new Date(log.created_at).toLocaleString('en-IN')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
