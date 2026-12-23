<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, Factory, LockKeyhole, UserRound, Eye, EyeOff, Moon, Sun } from '@lucide/vue'
import { api } from '../services/api'
import { lines, lineEquipmentTypes, safetyEquipmentTypes } from '../stores/factory'
import { useTheme } from '../composables/useTheme'
const { isLight, toggleTheme } = useTheme()
const router=useRouter(),username=ref('admin'),password=ref('admin123'),show=ref(false),loading=ref(false),error=ref('')
const deviceCount=lines.reduce((total,line)=>total+line.sourceLines.reduce((sum,code)=>sum+(lineEquipmentTypes[code]?.length||0)+safetyEquipmentTypes.length,0),0)
async function login(){
  error.value=''
  if(!username.value||!password.value){error.value='请输入用户名和密码';return}
  loading.value=true
  try{
    const result=await api.post('/api/auth/login',{username:username.value,password:password.value})
    localStorage.setItem('dt_session',result.data.token);localStorage.setItem('dt_username',username.value)
    localStorage.setItem('dt_user',result.data.displayName);localStorage.setItem('dt_role',result.data.role)
    router.replace('/overview')
  }catch{error.value='用户名或密码错误，或后端服务未启动'}
  finally{loading.value=false}
}
</script>
<template>
  <main class="login">
    <button class="login-theme" type="button" :title="isLight?'切换到夜间模式':'切换到白天模式'" :aria-label="isLight?'切换到夜间模式':'切换到白天模式'" @click="toggleTheme"><Sun v-if="isLight"/><Moon v-else/></button>
    <section class="login-visual">
      <div class="login-brand"><span><Factory/></span><b>恒智数字工厂</b><small>HENGZHI DIGITAL TWIN</small></div>
      <div class="visual-content"><span class="form-kicker">CONNECTING THE PHYSICAL & DIGITAL</span><h1>让制造，更有洞察力<span>.</span></h1><p>设备互联、实时孪生与协同控制<br>在一个工作台，看见完整生产现场。</p>
        <div class="blueprint"><svg viewBox="0 0 640 280" role="img" aria-label="连续制造线工序示意图"><defs><linearGradient id="machineFill" x2="0" y2="1"><stop stop-color="#25445d"/><stop offset="1" stop-color="#132739"/></linearGradient><pattern id="factoryGrid" width="32" height="20" patternUnits="userSpaceOnUse"><path d="M32 0H0V20" fill="none" stroke="#284258" stroke-width=".6"/></pattern></defs><path d="M20 170 320 25 620 170 320 270Z" fill="url(#factoryGrid)" stroke="#2d4f64"/><g fill="url(#machineFill)" stroke="#5b8eaa" stroke-linejoin="round"><path d="m75 153 68-34 398 0 0 29-69 35H75Z"/><path d="m75 153 398 0 68-34M473 153v30" fill="none"/><path d="M118 142v55m57-55v55m245-45v55m55-50v50" stroke-width="4"/><path d="m75 115 30-15 44 20v48l-30 15-44-20Z"/><path d="m75 115 44 20 30-15M119 135v48" fill="none"/><path d="M239 137V65l58-29 65 29v73l-21 11V84l-44-19-38 19v64Z"/><path d="m239 65 58 28 65-28m-65 28v45" fill="none"/><path d="m278 102 19-9 28 13v36l-19 9-28-13Z"/><path d="m410 117 30-15 52 24v46l-30 15-52-24Z"/><path d="m410 117 52 24 30-15m-30 15v46" fill="none"/></g><g fill="#57cfe9"><path d="m177 137 13-6 10 5-13 7Zm24 0 13-6 10 5-13 7Zm24 0 13-6 10 5-13 7Zm127 0 13-6 10 5-13 7Zm24 0 13-6 10 5-13 7Z"/><circle cx="123" cy="152" r="3"/><circle cx="319" cy="80" r="3"/><circle cx="473" cy="152" r="3"/></g><g font-family="Segoe UI,Microsoft YaHei" fill="#8cb4cd" font-size="10"><text x="67" y="232">01 / 托盘上料</text><text x="264" y="24">02 / 铣削加工</text><text x="447" y="223">03 / 视觉复核</text></g><g fill="none" stroke="#47758e" stroke-dasharray="3 4"><path d="M106 190v26"/><path d="M302 31v-1"/><path d="M472 185v22"/></g></svg><span class="blueprint-label">PRODUCTION LINE / DIGITAL BLUEPRINT</span></div>
        <div class="visual-stats"><div><b>{{lines.length}}<small>条</small></b><span>一体化生产线</span></div><div><b>{{deviceCount}}<small>台</small></b><span>生产与安全设备</span></div><div><b>3D</b><span>实时数字孪生</span></div></div>
      </div><footer><i></i> 精密机电连续制造线 · 数字化运营平台</footer>
    </section>
    <section class="login-form"><form @submit.prevent="login"><div class="mobile-brand"><Factory/><b>恒智数字工厂</b></div><span class="form-kicker">WELCOME TO YOUR WORKSPACE</span><h2>进入生产工作台</h2><p>登录以查看产线、追踪设备与协同生产。</p><label><span>用户名</span><div class="field"><UserRound/><input v-model="username" autocomplete="username" placeholder="请输入用户名"></div></label><label><span>密码</span><div class="field"><LockKeyhole/><input v-model="password" :type="show?'text':'password'" autocomplete="current-password" placeholder="请输入密码"><button type="button" :title="show?'隐藏密码':'显示密码'" @click="show=!show"><EyeOff v-if="show"/><Eye v-else/></button></div></label><div class="access-note"><LockKeyhole/>内部系统 · 授权访问</div><p v-if="error" class="error" role="alert">{{error}}</p><button class="login-btn" :class="{ 'login-btn--light': isLight }" type="submit" :disabled="loading" :aria-busy="loading"><span>{{loading?'正在验证账号':'登录工作台'}}</span><ArrowRight/></button><div class="login-features"><span>实时监测</span><i></i><span>安全联锁</span><i></i><span>工序协同</span></div></form><footer>© 2026 恒智数字工厂 · HENGZHI</footer></section>
  </main>
</template>
<style scoped>
.login{min-height:100vh;display:grid;grid-template-columns:minmax(460px,1.2fr) minmax(400px,.8fr);background:#0b1522}.login-visual{position:relative;overflow:hidden;background:radial-gradient(ellipse at 70% 40%,#17324855,transparent 60%),#0d1b2a;border-right:1px solid #24384b;min-height:100vh;padding:38px 5vw;display:flex;align-items:center}.login-brand{position:absolute;top:32px;left:5vw;display:flex;align-items:center;gap:11px}.login-brand>span{width:34px;height:34px;display:grid;place-items:center;background:#50cce910;border:1px solid #367089;border-radius:8px;color:#7cdaed}.login-brand svg{width:18px}.login-brand b{font-size:15px;font-weight:500}.login-brand small{color:#5c829d;font-size:8px;letter-spacing:1.5px;margin-left:5px}.visual-content{width:100%;max-width:680px;padding-top:50px}.form-kicker{font-size:9px;font-weight:600;letter-spacing:2px;color:#6ba5bf}.visual-content h1{font-size:clamp(29px,2.6vw,45px);font-weight:600;letter-spacing:1px;margin:19px 0}.visual-content h1>span{color:var(--teal);padding-left:6px}.visual-content>p{font-size:13px;line-height:1.9;color:#8fa9be}.blueprint{margin:14px -20px 20px}.blueprint svg{width:100%;display:block}.blueprint-label{display:block;font:8px Consolas;letter-spacing:2px;color:#4f7791;text-align:center}.visual-stats{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid #294053;padding-top:24px;gap:25px}.visual-stats b{display:block;font:28px Bahnschrift,Consolas;color:#c7e8f4}.visual-stats small{font-size:11px;color:#7898af;margin-left:6px}.visual-stats span{display:block;font-size:11px;color:#7796ac;margin-top:7px}.login-visual>footer{position:absolute;bottom:25px;color:#607e94;font-size:10px;display:flex;align-items:center;gap:6px}.login-visual>footer i{width:4px;height:4px;border-radius:50%;background:#5ad4a3}.login-form{position:relative;display:grid;place-items:center;padding:40px;background:#0b1522}.login-form form{width:min(360px,100%)}.login-form h2{font-size:27px;font-weight:600;letter-spacing:.2px;margin:17px 0 10px}.login-form form>p{font-size:12px;color:#7d98af;margin-bottom:34px}.login-form label>span{display:block;font-size:12px;color:#aec0d0;margin-bottom:10px}.field{height:47px;border:1px solid #2b4358;border-radius:7px;display:flex;align-items:center;gap:11px;padding:0 13px;margin-bottom:24px;background:#101f30;transition:border-color .2s,box-shadow .2s}.field:focus-within{border-color:#50cce9;box-shadow:0 0 0 3px #50cce90c}.field>svg{width:16px;color:#6c8ca5;flex-shrink:0}.field input{min-width:0;flex:1;border:0;outline:0;background:transparent;color:#dae9f4;height:100%;font-size:13px}.field button{display:grid;place-items:center;background:transparent;border:0;color:#7e9bb2;cursor:pointer;padding:0}.field button svg{width:16px}.access-note{display:flex;align-items:center;gap:6px;color:#67859c;font-size:11px;margin-top:-7px}.access-note svg{width:12px}.login-form form>.error{color:var(--red);font-size:12px;margin:16px 0 -14px}.login-features{display:flex;align-items:center;justify-content:center;gap:12px;color:#56758d;font-size:10px;margin-top:25px}.login-features i{width:3px;height:3px;border-radius:50%;background:#35556c}.login-form>footer{position:absolute;bottom:25px;color:#456379;font-size:9px;letter-spacing:.8px}.mobile-brand{display:none}@media(max-width:1000px){.login-brand small{display:none}.login-visual{padding-inline:4vw}.visual-content h1{font-size:28px}.visual-stats{gap:10px}}@media(max-width:800px){.login{display:block}.login-visual{display:none}.login-form{min-height:100vh;padding:28px}.mobile-brand{display:flex;gap:9px;align-items:center;margin-bottom:40px;color:#9dc6db}.mobile-brand svg{width:21px}.mobile-brand b{font-size:14px;font-weight:500}.login-form h2{font-size:26px}}
.login-theme{position:fixed;top:22px;right:22px;z-index:10;width:36px;height:36px;display:grid;place-items:center;border:1px solid #2b4358;border-radius:8px;background:rgba(15,31,48,.72);color:#8fb6c9;cursor:pointer;transition:color .18s,border-color .18s,background .18s}
.login-theme:hover{border-color:var(--teal);color:var(--teal)}
.login-theme svg{width:17px;height:17px}
.login-btn {
  --login-fill: #152c43;
  --login-hover: #1d3a53;
  --login-edge: #365a72;
  --login-ink: #edf5fa;
  --login-accent: #70cbd8;
  --login-arrow-fill: #1d3b51;
  width: 100%;
  min-height: 45px;
  margin-top: 28px;
  padding: 6px 8px 6px 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  background: var(--login-fill);
  border: 1px solid var(--login-edge);
  border-radius: 7px;
  color: var(--login-ink);
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}
.login-btn--light {
  --login-fill: #203d60;
  --login-hover: #294b70;
  --login-edge: #315175;
  --login-ink: #f4f9fe;
  --login-accent: #a3dce7;
  --login-arrow-fill: #2e4e70;
}
.login-btn svg {
  box-sizing: content-box;
  width: 15px;
  height: 15px;
  padding: 6px;
  border-radius: 4px;
  flex-shrink: 0;
  color: var(--login-accent);
  background: var(--login-arrow-fill);
}
.login-btn:hover:not(:disabled) {
  border-color: var(--login-accent);
  background: var(--login-hover);
}
.login-btn:focus-visible { outline: 2px solid var(--teal); outline-offset: 3px; }
.login-btn:disabled { opacity: .65; cursor: wait; }
</style>
