import { createApp } from 'vue';
import { createPinia } from 'pinia';
import '@fontsource-variable/inter/index.css';
import '@/shared/styles/global.css';
import '@/shared/styles/forms.css';
import App from '@/app/App.vue';
import { router } from '@/app/router';

createApp(App).use(createPinia()).use(router).mount('#app');
