import { createApp } from 'vue';
import NotebookApp from './NotebookApp';
import { Quasar } from 'quasar';
import quasarUserOptions from '/src/quasar-user-options';
import initData from "/src/screenx/initData";


initData().then(props=>{
    const app = createApp(NotebookApp, props);
    app.use(Quasar, quasarUserOptions).mount('#app');
})
