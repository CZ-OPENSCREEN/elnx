<template>
    <form @submit="presubmit" ref="batchForm">
        <div class="d-grid grid-gap-15">
            <div :key="f" v-for="f in frm.field_list">

                <div class="flex items-center q-gutter-md">
                    <q-btn
                        color="primary" @click="keepMap[f]=!keepMap[f]"
                        :icon="icon(f)" round flat
                    >
                        <q-tooltip>{{tooltip(f)}}</q-tooltip>
                    </q-btn>
                    <BatchTagWidget
                        v-if="fieldType(f) == 'BatchTagWidget'"
                        class="col"
                        v-bind="fieldsCfg[f]"
                        :disable="keepMap[f]"
                        :ids="pks" />
                    <component
                        v-else
                        class="col"
                        :is="fieldType(f)"
                        v-bind="fieldsCfg[f]"
                        :disable="keepMap[f]" />
                </div>
            </div>
        </div>
        <q-btn
            label="Submit" type="submit" color="accent" class="q-my-lg"
            :disable="Object.values(keepMap).filter(v=>!v).length == 0"
        ></q-btn>
    </form>

    <q-dialog persistent :modelValue="submitData !== null">
        <q-card>
            <q-card-section>
                <div class="flex no-wrap">
                    <q-icon name="fa fa-exclamation-triangle" color="warning" size="lg" class="q-mr-md">
                    </q-icon>
                    <span style="font-size: 1.3em;">
                        Are you absolutely sure you want to batch update {{pks.length}} records?
                    </span>
                </div>
                <div>
                    <div class="text-h6">Fields that will be updated:</div>
                    <ul>
                        <li :key="field" v-for="(val, field) in changed">
                            <b>{{field}}</b>: {{val}}
                        </li>
                    </ul>
                </div>

            </q-card-section>
            <q-card-actions>
                <q-btn label="Update" color="accent" @click="submit" :loading="loading"></q-btn>
                <q-btn label="Cancel" color="primary" @click="submitData=null" :disable="loading"></q-btn>
            </q-card-actions>
        </q-card>
    </q-dialog>
</template>

<script>
    import axios from "axios";
    import {ref, toRefs, computed} from "vue";
    import {QInput, QSelect, QToggle} from "quasar";

    import DateTimeInput from "./DateTimeInput.vue";
    import ModelAutocomplete from "./ModelAutocomplete.vue";
    import BatchManyToManyManager from "./BatchManyToManyManager.vue";
    import BatchTagWidget from "./BatchTagWidget.vue";
    import QToggleExplicit from "./QToggleExplicit.vue";

    import {form} from "@maddogcz/djangoforms";

    export default {
        props: ["url", "pks", "form"],
        emits: ["success"],
        components: {
            /*QCheckbox, */DateTimeInput, QInput, QSelect, QToggle, ModelAutocomplete,
            BatchManyToManyManager, BatchTagWidget, QToggleExplicit,
        },
        setup(props){
            const {form: f, pks} = toRefs(props);
            const frm = ref(f);
            const keepMap = ref({});
            const {fieldType: ft, fieldsCfg, errors, getErrors, data} = form(frm);
            function fieldType(name){
                const f = frm.value.fields[name];
                if(f.widget == "ModelAutocomplete" && f.multiple){
                    return "BatchManyToManyManager";
                }
                else if(f.widget == "TagWidget"){
                    return "BatchTagWidget";
                }
                else if(f.widget == "CheckboxInput"){
                    return "QToggleExplicit";
                }

                return ft(name);
            }

            // const fieldsCfg = computed(function(){
            //     const res = {};
            //     for(const field of f.value.field_list){
            //         res[field] = fcfg(field);
            //         const ft = fieldType(field);
            //         if(ft == "BatchTagWidget"){
            //             res[field]["ids"] = pks.value;
            //         }
            //     }
            //     return res;
            // });

            for(const f of frm.value.field_list){
                keepMap.value[f] = true;
            }

            return {
                fieldType,
                keepMap,
                frm,
                batchForm: ref(null),
                errors,
                getErrors,
                data,
                fieldsCfg: fieldsCfg(),
            }
        },
        data(){
            return {
                submitData: null,
                loading: false,
            }
        },
        methods: {
            presubmit(evt){
                evt.preventDefault();
                const fd = new FormData(this.batchForm);
                if([...fd.keys()].length == 0){
                    this.$q.notify({
                        message: "No fields modified",
                        type: "warning",
                    })
                    return;
                }
                fd.set("csrfmiddlewaretoken", this.$q.cookies.get("csrftoken"));
                fd.set("pks", JSON.stringify(this.pks));
                this.submitData = fd;

            },
            async submit(){
                this.loading = true;
                const res = (await axios.post(this.url, this.submitData)).data;
                this.loading = false;
                if(!res.status){
                    if(res.form){
                        this.errors = this.getErrors(res.form.errors);
                    }
                }
                else{
                    this.$q.notify({
                        message: "Records updated",
                        type: "positive",
                    });
                    this.$emit("success");
                }

            },
            icon(f){
                if(this.keepMap[f]){
                    return "fa fa-lock";
                }
                else{
                    return "far fa-lock-open";   
                }
            },
            tooltip(f){
                return `${this.keepMap[f] ? 'Unlock' : 'Lock'} field`;
            }
        },
        computed: {
            changed(){
                const res = {};
                for(const f of Object.keys(this.form.fields)){
                    let sv = this.submitData.get(f);
                    const field = this.form.fields[f];
                    if(sv !== null){
                        let val = this.data[f];
                        if(val.constructor === Object && val.label){
                            if(val.value == ""){
                                val = "";
                            }
                            else{
                                val = val.label;
                            }
                        }
                        if(val === ""){
                            val = "-- EMPTY --";
                        }
                        res[field.label] = val;
                    }
                }
                return res;
            }
        }

    }
</script>
