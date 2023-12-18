<template>
	<form @submit.prevent="submit" ref="formEl" class="sx-form">
        <div class="d-grid grid-gap-1 grid-md-col-2 q-pa-md">
            <q-input
                v-for="f in ['username', 'email', 'first_name', 'last_name', 'passwd', 'passwd_again']"
                :key="f" v-bind="fieldCfg(f)"
            ></q-input>

            <!-- <q-input
                v-if="!data.ldap"
                v-for="f in ['passwd', 'passwd_again']"
                :key="f" v-bind="fieldCfg(f)"
            ></q-input> -->
            
            <template v-if="twofa">
                <q-btn class="q-pa-none" dense color="primary">
                    <q-toggle left-label v-bind="fieldCfg('twofa_enabled')" color="sx-green" class="full-width justify-between q-pl-md fs-08"></q-toggle>
                </q-btn>
                <div class="twofa-method">
                    <q-tooltip v-if="!data.twofa_enabled">
                        You have to enable two-factor authentication
                    </q-tooltip>

                    <q-select v-bind="fieldCfg('twofa_method')" :readonly="!data.twofa_enabled">
                        <template #after v-if="data.twofa_enabled && data.twofa_authenticator && data.twofa_method == 'auth'">
                            <q-btn icon="far fa-qrcode" color="primary" class="q-py-md">
                                <q-tooltip>Show QR code</q-tooltip>
                                <q-menu v-model="showQR">
                                    <q-card>
                                        <q-card-section>
                                            <div>
                                                Scan this QR code with your authenticator app.
                                            </div>
                                            <canvas ref="qrcanvas"></canvas>
                                        </q-card-section>
                                    </q-card>
                                </q-menu>
                            </q-btn>
                        </template>
                    </q-select>
                </div>
            </template>
        </div>
        <div class="flex justify-end q-pa-sm bg-sx-light-gray">
            <q-btn class="fs-08" type="submit" icon="fas fa-check-circle" color="sx-dark-green" label="Update"></q-btn>
        </div>
    </form>
</template>

<style scoped>
    .twofa-method label.q-field[aria-readonly="true"]{
        opacity: 0.7;
        background-color: var(--sx-light-gray);
    }
</style>

<script>
	import {form} from "@maddogcz/djangoforms";
    import {ref, toRefs, watch} from "vue";
    import axios from "axios";
    import QRCode from "qrcode";
    
    import {urls} from "@screenx/core/utils";

    const passwords = new Set(["passwd", "passwd_again"]);
    let initData;
    export default {
        props: ["form", "twofa"],
        setup(props){
            const {form: userForm} = toRefs(props);
            function cfgExtend(fname, field, cfg){
                if(passwords.has(fname)){
                    cfg["autocomplete"] = "new-password";
                }
            }
            const {fieldCfg, data, errors, getErrors, getData} = form(userForm, cfgExtend);
            initData = {...data.value};

            const qrcanvas = ref(null);
            watch(qrcanvas, function(canvas){
                if(canvas){
                    QRCode.toCanvas(canvas, data.value.twofa_authenticator);
                }
            });

            const showQR = ref(false);

            return {
                formEl: ref(null), fieldCfg, data, qrcanvas, getData, errors, getErrors, showQR
            }
        },
        methods: {
            async submit(){
                const fd = new FormData(this.formEl);
                fd.set("csrfmiddlewaretoken", this.$q.cookies.get("csrftoken"));
                const res = (await axios.post(await urls("profile"), fd)).data;
                if(res.status){
                    this.errors = this.getErrors();
                    const rfd = res.form.data;
                    if(
                        !initData.twofa_enabled || initData.twofa_method != 'auth'
                        && (rfd.twofa_enabled && rfd.twofa_method == 'auth') 
                    ){
                        this.showQR = true;
                    }
                    this.data = this.getData(rfd);
                    initData = {...rfd};
                    this.$q.notify({
                        message: "Profile updated",
                        type: "positive"
                    })
                }
                else{
                    this.errors = this.getErrors(res.form.errors);
                }
            }
        }
    }
</script>