<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { KeyRound, LogOut, Repeat2, ShieldCheck, UserRound } from '@lucide/vue'
import { api } from '../services/api'

const router = useRouter()
const username = localStorage.getItem('dt_username') || 'admin'
const displayName = localStorage.getItem('dt_user') || '系统用户'
const role = localStorage.getItem('dt_role') || 'ADMIN'
const roleName = ({ ADMIN:'系统管理员', MAINTAINER:'维护工程师', OPERATOR:'生产操作员' } as Record<string,string>)[role] || '访客'
const permissions = ({ ADMIN:['系统配置','生产控制','安全联锁','告警处置'], MAINTAINER:['单机点动','故障注入','安全复位','告警处置'], OPERATOR:['自动模式','启动整线','停止整线','查看监控'] } as Record<string,string[]>)[role] || []
const currentPassword = ref(''), newPassword = ref(''), confirmPassword = ref(''), message = ref(''), saving = ref(false)
const contactEmail = ref(localStorage.getItem('dt_email') || ''), contactPhone = ref(localStorage.getItem('dt_phone') || ''), contactMessage = ref('')
const roleNotice = ({ ADMIN:'管理员可配置系统、处置高优先级告警；涉及主电源和安全联锁的操作必须遵守现场审批流程。', MAINTAINER:'维护工程师可进行点动、检修和故障注入；检修前必须确认现场无人，并保留人身安全保护。', OPERATOR:'操作员仅执行授权的生产控制；发现 P1/P2 安全告警时应立即停机、撤离危险区并通知维护人员。' } as Record<string,string>)[role] || '请遵守现场安全管理制度和最小权限原则。'

function clearSession(){ ['dt_session','dt_username','dt_user','dt_role'].forEach(key=>localStorage.removeItem(key)) }
function switchAccount(){ clearSession(); router.replace('/login') }
function logout(){ clearSession(); router.replace('/login') }
function saveContact(){ localStorage.setItem('dt_email', contactEmail.value.trim()); localStorage.setItem('dt_phone', contactPhone.value.trim()); contactMessage.value = '联系方式已保存（课程设计演示数据保存在当前浏览器）'; window.setTimeout(() => contactMessage.value = '', 2500) }
async function changePassword(){
  message.value = ''
  if (newPassword.value.length < 6) { message.value = '新密码至少需要 6 位'; return }
  if (newPassword.value !== confirmPassword.value) { message.value = '两次输入的新密码不一致'; return }
  saving.value = true
  try {
    await api.post('/api/auth/change-password', { username, currentPassword: currentPassword.value, newPassword: newPassword.value })
    message.value = '密码修改成功，即将返回登录页'
    window.setTimeout(switchAccount, 900)
  } catch (error:any) { message.value = error?.response?.data?.message || '密码修改失败' }
  finally { saving.value = false }
}
</script>

<template><div class="page"><div class="page-head"><div><h1>个人中心</h1><p>查看当前身份、权限、联系方式和账号安全设置</p></div></div><section class="profile-grid"><div class="panel identity"><div class="avatar"><UserRound/></div><h2>{{ displayName }}</h2><p class="mono">{{ username }}</p><span class="role"><ShieldCheck/>{{ roleName }}</span><div class="permission"><b>当前权限</b><span v-for="item in permissions" :key="item">{{ item }}</span></div><div class="account-actions"><button class="btn" @click="switchAccount"><Repeat2/>切换账号</button><button class="btn danger" @click="logout"><LogOut/>退出登录</button></div><div class="identity-state"><span class="state-dot"></span><span>账号状态：正常</span><small>最近登录：本次会话</small></div></div><div class="profile-main"><div class="panel contact"><div class="panel-head"><h2><UserRound/>联系方式</h2><span>用于告警通知</span></div><div class="contact-form"><label>绑定邮箱<input v-model="contactEmail" type="email" placeholder="例如：name@company.com"></label><label>绑定手机号<input v-model="contactPhone" type="tel" placeholder="例如：138****8888"></label><button class="btn primary" @click="saveContact">保存联系方式</button><p v-if="contactMessage" class="message">{{ contactMessage }}</p></div></div><div class="panel security"><div class="panel-head"><h2><KeyRound/>修改密码</h2><span>账号安全</span></div><form @submit.prevent="changePassword"><label>当前密码<input v-model="currentPassword" type="password" autocomplete="current-password" required placeholder="输入当前登录密码"></label><label>新密码<input v-model="newPassword" type="password" autocomplete="new-password" required minlength="6" placeholder="至少 6 位"></label><label>确认新密码<input v-model="confirmPassword" type="password" autocomplete="new-password" required minlength="6" placeholder="再次输入新密码"></label><p v-if="message" class="message">{{ message }}</p><button class="btn primary" :disabled="saving"><KeyRound/>{{ saving ? '正在更新' : '更新密码' }}</button></form><div class="security-note"><b>安全提示</b><p>修改成功后当前会话将退出，需要使用新密码重新登录。课程设计版本中密码仅保存在当前后端运行周期内。</p></div></div><div class="panel role-note"><div class="panel-head"><h2><ShieldCheck/>当前角色操作须知</h2><span>{{ roleName }}</span></div><p>{{ roleNotice }}</p><div class="notice-grid"><span>最小权限原则</span><span>异常先停机再处置</span><span>检修必须人工确认</span></div></div></div></section></div></template>

<style scoped>.profile-grid{display:grid;grid-template-columns:340px minmax(0,1fr);gap:16px;align-items:start}.profile-main{display:grid;gap:16px}.identity{text-align:center;padding:30px;background:linear-gradient(160deg,#13253a,#0a1623)}.avatar{width:78px;height:78px;margin:auto;display:grid;place-items:center;border-radius:50%;background:rgba(39,215,199,.07);border:1px solid rgba(39,215,199,.35);color:var(--teal);box-shadow:0 0 0 7px rgba(39,215,199,.025),0 0 25px rgba(39,215,199,.08)}.avatar svg{width:35px}.identity h2{font-size:20px;margin:17px 0 5px}.identity>p{font-size:10px;color:var(--muted)}.role{display:inline-flex;align-items:center;gap:5px;margin-top:9px;padding:6px 10px;background:rgba(39,215,199,.08);border:1px solid rgba(39,215,199,.2);color:var(--teal);font-size:10px}.role svg{width:14px}.permission{text-align:left;margin:25px 0 19px;padding-top:17px;border-top:1px solid var(--line)}.permission b{display:block;font-size:11px;margin-bottom:10px}.permission span{display:inline-block;padding:6px 8px;margin:0 6px 6px 0;background:#0b1826;border:1px solid #233b50;color:#83a3b8;font-size:9px}.account-actions{display:flex;justify-content:center;gap:8px}.account-actions svg,.security .btn svg,.contact .panel-head svg,.role-note .panel-head svg{width:15px}.identity-state{display:grid;grid-template-columns:auto 1fr;gap:4px 7px;text-align:left;margin-top:25px;padding:13px;background:#091522;border:1px solid #1c3246;color:#8ba6b9;font-size:10px}.identity-state small{grid-column:2;color:var(--muted);font-size:9px}.state-dot{width:7px;height:7px;margin-top:3px;border-radius:50%;background:var(--green);box-shadow:0 0 8px rgba(56,214,159,.5)}.panel-head h2{display:flex;align-items:center;gap:7px}.security form,.contact-form{max-width:620px;padding:22px}.security label,.contact label{display:block;font-size:10px;font-weight:600;margin-bottom:15px;color:#9cb3c3}.security input,.contact input{width:100%;height:41px;margin-top:7px;border:1px solid #2a4359;border-radius:2px;padding:0 12px;outline:none;background:#0a1623;color:var(--ink)}.security input:focus,.contact input:focus{border-color:var(--teal);box-shadow:0 0 0 3px rgba(39,215,199,.06)}.message{padding:10px;background:rgba(39,215,199,.07);color:var(--teal);font-size:10px}.security-note{margin:0 22px 22px;padding:14px;background:#0a1623;border-left:2px solid var(--blue)}.security-note b{font-size:10px}.security-note p,.role-note>p{font-size:9px;color:var(--muted);line-height:1.7;margin:5px 0 0}.contact-form{display:grid;grid-template-columns:1fr 1fr;gap:4px 14px}.contact-form .btn,.contact-form .message{grid-column:1/-1;justify-self:start}.role-note{padding-bottom:18px}.role-note>p{padding:0 22px}.notice-grid{display:flex;gap:8px;padding:14px 22px 0;flex-wrap:wrap}.notice-grid span{padding:7px 9px;background:#0a1724;border:1px solid #223a4f;color:#809fb4;font-size:9px}@media(max-width:800px){.profile-grid{grid-template-columns:1fr}.contact-form{grid-template-columns:1fr}}
</style>
