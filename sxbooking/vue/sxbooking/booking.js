import { createApp } from 'vue';
import BookingApp from './BookingApp';
import { Quasar } from 'quasar';
import quasarUserOptions from '/src/quasar-user-options';
import initData from "/src/screenx/initData";


initData().then(props=>{
    const app = createApp(BookingApp, props);
    app.use(Quasar, quasarUserOptions).mount('#app');
})
