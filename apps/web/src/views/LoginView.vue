<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Factory, LockKeyhole, UserRound, Eye, EyeOff } from '@lucide/vue'
import { api } from '../services/api'
const router = useRouter(), username = ref('admin'), password = ref('admin123'), show = ref(false), loading = ref(false), error = ref('')
async function login(){ error.value=''; if(!username.value||!password.value){error.value='请输入用户名和密码';return} loading.value=true; try{const result=await api.post('/api/auth/login',{username:username.value,password:password.value});localStorage.setItem('dt_session',result.data.token);localStorage.setItem('dt_username',username.value);localStorage.setItem('dt_user',result.data.displayName);localStorage.setItem('dt_role',result.data.role);router.replace('/overview')}catch{error.value='用户名或密码错误，或后端服务未启动'}finally{loading.value=false} }
</script>
<template><main class="login"><section class="login-visual"><div class="visual-content"><span class="brand-icon"><Factory/></span><h1>恒智数字工厂</h1><p>传送带流水线数字孪生管理系统</p><div class="factory-lines"><i></i><i></i><i></i><i></i></div><div class="visual-stats"><div><b>3</b><span>智能产线</span></div><div><b>48</b><span>生产与安全设备</span></div><div><b>P1</b><span>人身安全优先</span></div></div></div><footer>设备互联 · 安全联锁 · 实时仿真</footer></section><section class="login-form"><form @submit.prevent="login"><div class="mobile-brand"><Factory/><b>恒智数字工厂</b></div><span class="form-kicker">FACTORY OPERATIONS</span><h2>欢迎登录</h2><p>请输入企业账号进入数字孪生控制中心</p><label><span>用户名</span><div class="field"><UserRound/><input v-model="username" autocomplete="username" placeholder="请输入用户名"></div></label><label><span>密码</span><div class="field"><LockKeyhole/><input v-model="password" :type="show?'text':'password'" autocomplete="current-password" placeholder="请输入密码"><button type="button" :title="show?'隐藏密码':'显示密码'" @click="show=!show"><EyeOff v-if="show"/><Eye v-else/></button></div></label><div class="form-options"><label><input type="checkbox" checked> 记住账号</label><span>内部系统 · 授权访问</span></div><p v-if="error" class="error">{{ error }}</p><button class="login-btn" :disabled="loading"><span v-if="loading" class="loading"></span>{{ loading?'正在验证':'登录系统' }}</button></form><footer>© 2026 恒智工业科技 · Digital Twin Platform</footer></section></main></template>
<style scoped>
.login{min-height:100vh;display:grid;grid-template-columns:minmax(420px,1.15fr) minmax(420px,.85fr);background:#fff}.login-visual{position:relative;overflow:hidden;background:#102d30;color:#fff;padding:8vh 7vw;display:flex;align-items:center}.login-visual::before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#102d30ee,#123c3edd),repeating-linear-gradient(0deg,transparent 0 39px,#ffffff08 40px),repeating-linear-gradient(90deg,transparent 0 39px,#ffffff08 40px)}.visual-content{position:relative;z-index:1;max-width:650px}.brand-icon{width:58px;height:58px;display:grid;place-items:center;border:1px solid #54bbb2;background:#0b696a}.brand-icon svg{width:31px}.visual-content h1{font-size:38px;margin:27px 0 8px;letter-spacing:0}.visual-content>p{font-size:17px;color:#a7c6c7;margin:0}.factory-lines{height:150px;margin:45px 0 30px;display:flex;align-items:flex-end;gap:14px;border-bottom:2px solid #5bbfb577}.factory-lines i{display:block;width:70px;background:#1c5f61;border:1px solid #3f9290}.factory-lines i:nth-child(1){height:70px}.factory-lines i:nth-child(2){height:125px}.factory-lines i:nth-child(3){height:95px}.factory-lines i:nth-child(4){height:140px;width:120px}.visual-stats{display:flex;gap:45px}.visual-stats b,.visual-stats span{display:block}.visual-stats b{font-size:27px}.visual-stats span{font-size:11px;color:#89afb0;margin-top:5px}.login-visual>footer{position:absolute;bottom:28px;z-index:1;color:#70999a;font-size:10px}.login-form{position:relative;display:grid;place-items:center;padding:40px}.login-form form{width:min(380px,100%)}.form-kicker{color:var(--teal);font-size:10px;font-weight:700}.login-form h2{font-size:28px;margin:10px 0 8px}.login-form form>p{font-size:12px;color:#71818a;margin:0 0 32px}.login-form label>span{display:block;font-size:11px;color:#52636c;margin:0 0 7px}.field{height:45px;border:1px solid #ccd7db;border-radius:4px;display:flex;align-items:center;padding:0 12px;margin-bottom:19px}.field:focus-within{border-color:var(--teal);box-shadow:0 0 0 3px #0f8b8d14}.field>svg{width:17px;color:#71858d}.field input{flex:1;border:0;outline:0;height:100%;padding:0 10px}.field button{border:0;background:transparent;color:#74868e;cursor:pointer}.field button svg{width:17px}.form-options{display:flex;align-items:center;justify-content:space-between;font-size:10px;color:#7a8b93}.form-options label{display:flex;align-items:center;gap:5px}.login-btn{width:100%;height:45px;margin-top:22px;border:0;border-radius:4px;background:var(--teal);color:#fff;font-weight:650;cursor:pointer}.login-btn:hover{background:var(--teal-dark)}.login-btn:disabled{opacity:.7}.loading{display:inline-block;width:13px;height:13px;margin-right:8px;border:2px solid #ffffff55;border-top-color:#fff;border-radius:50%;animation:spin .7s linear infinite}.error{color:var(--red)!important;margin:10px 0 -10px!important}.login-form>footer{position:absolute;bottom:22px;font-size:9px;color:#a0aab0}.mobile-brand{display:none}@keyframes spin{to{transform:rotate(360deg)}}@media(max-width:800px){.login{display:block;background:#f2f6f7}.login-visual{display:none}.login-form{min-height:100vh;padding:28px}.login-form form{padding:28px 22px;background:#fff;border:1px solid var(--line)}.mobile-brand{display:flex;align-items:center;gap:9px;color:var(--teal);margin-bottom:35px}.mobile-brand svg{width:25px}}
</style>

<style scoped>
/* —— v2 视觉：登录页的深色玻璃与浮层表单 —— */
.login{grid-template-columns:minmax(420px,1.05fr) minmax(420px,.95fr);gap:18px;padding:18px;min-height:100vh;background:transparent}
.login-visual{
  border-radius:28px;padding:7vh 5vw;
  background:linear-gradient(150deg,#0a2b31 0%,#0a3f45 46%,#0a6064 100%);
  box-shadow:0 40px 80px -52px rgba(3,24,29,.95),0 1px 0 rgba(255,255,255,.10) inset;
}
.login-visual::before{background:
  radial-gradient(620px 460px at 88% 6%,rgba(48,200,188,.30),transparent 62%),
  radial-gradient(520px 420px at 4% 100%,rgba(46,110,180,.28),transparent 60%),
  repeating-linear-gradient(0deg,transparent 0 39px,rgba(255,255,255,.045) 40px),
  repeating-linear-gradient(90deg,transparent 0 39px,rgba(255,255,255,.045) 40px)}
.brand-icon{
  width:62px;height:62px;border-radius:18px;border:1px solid rgba(120,235,224,.34);
  background:linear-gradient(150deg,rgba(30,186,176,.92),rgba(8,103,105,.92));
  box-shadow:0 20px 44px -22px rgba(40,220,205,.75),0 1px 0 rgba(255,255,255,.25) inset;
}
.brand-icon svg{width:33px}
.visual-content h1{font-size:42px;letter-spacing:-.025em}
.visual-content>p{font-size:17px;color:#b7d3d3}
.factory-lines i{border-radius:12px 12px 0 0;background:linear-gradient(180deg,rgba(42,150,150,.55),rgba(22,84,88,.45));border:1px solid rgba(122,222,216,.24);box-shadow:0 -14px 34px -22px rgba(80,230,220,.65)}
.visual-stats{gap:48px}
.visual-stats b{font-size:30px;font-variant-numeric:tabular-nums}
.visual-stats span{font-size:10.5px;letter-spacing:.04em}
.login-form{padding:40px}
.login-form form{
  width:min(404px,100%);padding:36px 34px;border-radius:26px;
  background:rgba(255,255,255,.66);border:1px solid rgba(255,255,255,.82);
  box-shadow:var(--shadow-md);backdrop-filter:blur(20px) saturate(1.2);-webkit-backdrop-filter:blur(20px) saturate(1.2);
}
.form-kicker{font-size:9.5px;letter-spacing:.17em}
.login-form h2{font-size:30px;letter-spacing:-.02em;margin:10px 0 8px}
.login-form form>p{font-size:12px;margin-bottom:30px}
.field{height:48px;border-radius:13px;border:1px solid rgba(12,48,56,.12);background:rgba(255,255,255,.72);padding:0 14px;margin-bottom:18px}
.field:focus-within{border-color:rgba(11,139,140,.5);box-shadow:0 0 0 3px rgba(11,139,140,.10)}
.form-options input[type="checkbox"]{accent-color:var(--teal)}
.login-btn{
  height:48px;border-radius:14px;border:0;color:#fff;
  background:linear-gradient(135deg,#12a09c,#087376);
  box-shadow:0 16px 30px -16px rgba(8,115,118,.9);
}
@media(max-width:680px){
  .login{padding:12px;gap:12px}
  .login-visual{border-radius:22px}
  .login-form form{padding:28px 22px;border-radius:22px;background:rgba(255,255,255,.72)}
  .visual-content h1{font-size:32px}
}
</style>
