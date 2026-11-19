<template>
	<form @submit.prevent="submit" ref="formEl" class="sx-form">
        <template v-for="f in ['twofa_auth_confirm', 'twofa_auth_confirm_key']">
            <input type="hidden" v-bind="fields[f]">
        </template>
        <div class="d-grid grid-gap-1 grid-md-col-2 q-pa-md">
            <q-input
                v-for="f in ['username', 'email', 'first_name', 'last_name', 'current_password', 'passwd', 'passwd_again', 'orcid']"
                :key="f" v-bind="fields[f]"
                :mask="f === 'orcid' ? '####-####-####-###X' : ''"
            >
                <q-tooltip v-if="fields[f].readonly">Read-only</q-tooltip>
            </q-input>
            <q-input v-bind="fields.url" />
            <q-select multiple use-chips v-bind="fields.phone_numbers" use-input @new-value="addPhone" name="" hint="Confirm by pressing ENTER"></q-select>
            <input type="hidden" :name="fields.phone_numbers.name" :value="fields.phone_numbers.modelValue.join(',')">
            <div class="q-pa-none"></div>
            <div v-if="twofa" class="d-grid grid-col-span-2 grid-md-col-2 grid-gap-1">
                <q-btn class="q-pa-none" dense color="primary">
                    <q-toggle left-label v-bind="fields.twofa_enabled" color="accent" class="full-width justify-between q-pl-md fs-08"></q-toggle>
                </q-btn>
                <div class="twofa-method">
                    <q-tooltip v-if="!data.twofa_enabled">
                        You have to enable two-factor authentication
                    </q-tooltip>

                    <q-select v-bind="fields.twofa_method" :readonly="!data.twofa_enabled">
                        <template #after v-if="data.twofa_enabled && data.twofa_authenticator && data.twofa_method == 'auth'">
                            <q-btn icon="sym_o_qr_code_2" color="primary" class="q-py-md">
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
                <q-dialog persistent v-model="authWarning" @hide="cleanOtp">
                    <q-card>
                        <dialog-header>
                            <!-- <q-icon name="sym_o_warning" color="warning" class="q-mx-md" /> Important -->
                            Confirm 2 factor authentication
                        </dialog-header>
                        <q-card-section>
                            <!-- <p>You just activated 2 factor authnetication using authenticator app.</p> -->
                            <p>
                                Please scan this QR code with your selected authenticator and confirm the settings by filling one-time password from your authenticator app in the field below and press 'confirm'.
                            </p>
                            <p>
                                Next time you log in, the system will require
                                one-time password that you will get from your authenticator app. <b>You won't be able to log in otherwise!</b>
                            </p>
                            <div class="flex justify-center">
                                <canvas ref="qrcanvas"></canvas>
                            </div>
                            <div class="flex justify-center">
                                <q-input style="font-size: 2.5em; width: 200px;" item-aligned mask="### ###" borderless
                                    fill-mask v-model="data.twofa_auth_confirm" hint="One-time password" @keydown.enter="submit"
                                    error-message="Wrong one-time password" :error="authConfirmError"
                                />
                            </div>
                        </q-card-section>
                        <q-card-actions align="right">
                            <q-btn label="Confirm" color="accent" @click="submit"></q-btn>
                        </q-card-actions>
                    </q-card>
                </q-dialog>
            </div>
            <slot></slot>
        </div>
        <div class="flex justify-end q-pa-sm bg-sx-light-gray">
            <q-btn class="fs-08" type="submit" icon="sym_o_check_circle" color="accent" label="Update"></q-btn>
        </div>
    </form>
</template>

<style scoped>
    label.q-field[aria-readonly="true"]{
        opacity: 0.7;
        background-color: var(--sx-light-gray);
    }
</style>

<script>
	import {form} from "@maddogcz/djangoforms";
    import {ref, toRefs, watch} from "vue";
    import {Notify, Cookies} from "quasar";
    import axios from "axios";
    import QRCode from "qrcode";
    import DialogHeader from "../DialogHeader.vue";

    import {urls} from "../../utils.js";

    const passwords = new Set(["passwd", "passwd_again"]);
    let initData;
    export default {
        props: ["form", "twofa", "extraData"],
        components: {DialogHeader},
        setup(props){
            const {form: userForm, extraData} = toRefs(props);
            function cfgExtend(fname, field, cfg){
                if(passwords.has(fname)){
                    cfg["autocomplete"] = "new-password";
                } else if(fname == "current_password"){
                    cfg["autocomplete"] = "current-password";
                } else if(fname == "username"){
                    cfg["autocomplete"] = "username";
                }
            }
            const {fieldsCfg, data, errors, getErrors, getData} = form(userForm, cfgExtend);
            initData = {...data.value};

            const qrcanvas = ref(null);
            const authenticatorConfirm = ref(null);
            watch(qrcanvas, function(canvas){
                if(canvas){
                    QRCode.toCanvas(canvas, authenticatorConfirm.value || data.value.twofa_authenticator);
                }
            });

            const showQR = ref(false);
            const authWarning = ref(false);
            const authConfirmError = ref(false);

            const formEl = ref(null);

            async function submit(){
                const fd = new FormData(formEl.value);
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                if(extraData.value){
                    fd.set("extraData", JSON.stringify(extraData.value));
                }
                const res = (await axios.post(await urls("profile"), fd)).data;
                if(res.status){
                    if(res.confirmAuth){
                        if(res.otpError){
                            authConfirmError.value = true;
                            return
                        }
                        authWarning.value = true;
                        authenticatorConfirm.value = res.twofa_authenticator;
                        data.value.twofa_auth_confirm_key = res.confirmAuth;
                        return;
                    }
                    const rfd = res.form.data;
                    errors.value = getErrors();
                    // if(
                    //     (!initData.twofa_enabled || initData.twofa_method != 'auth')
                    //     && (rfd.twofa_enabled && rfd.twofa_method == 'auth')
                    // ){
                    //     // this.showQR = true;
                    //     authWarning.value = true;
                    // }
                    data.value = getData(rfd);
                    initData = {...rfd};
                    authWarning.value = false;
                    Notify.create({
                        message: "Profile updated",
                        type: "positive"
                    })
                }
                else{
                    errors.value = getErrors(res.form.errors);
                }
            }

            function cleanOtp(){
                for(const d of ['twofa_auth_confirm', 'twofa_auth_confirm_key']){
                    data.value[d] = "";
                }
                authConfirmError.value = false;
            }

            function addPhone(val, done){
                if(val.match(/\+?\d{9,15}/)){
                    done(val);
                }
                else{
                    Notify.create({
                        message: "Invalid phone number",
                        type: "negative"
                    });
                }
            }

            return {
                formEl, fields: fieldsCfg(), data, qrcanvas, getData, showQR, authWarning, submit,
                authConfirmError, cleanOtp, errors, addPhone,
            }
        },
    }
</script>
