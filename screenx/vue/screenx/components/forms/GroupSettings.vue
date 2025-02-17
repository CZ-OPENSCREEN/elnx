<template>
    <div>
        <q-btn label="Ontology select" color="primary" @click="dialog=true" class="q-ma-md" />
        <q-list v-if="settings !== null">
            <template v-for="{label, items} in settings" :key="label">
                <q-item-label class="bg-primary text-white" header>{{label}}</q-item-label>
                <template v-for="i in items" :key="i.name">
                    <q-item>
                        <q-item-section>
                            <q-input v-bind="i.props" :label="i.label" v-model="i.value"></q-input>
                        </q-item-section>
                    </q-item>
                </template>
            </template>
            <q-item v-for="s in settings" :key="s.name">
            </q-item>
        </q-list>

        <q-dialog full-width full-height v-model="dialog">
            <q-card>
                <dialog-header>Select group pontologies</dialog-header>
                <q-card-section>
                    <ontology-select :group="group"></ontology-select>
                </q-card-section>
            </q-card>
        </q-dialog>
        <div class="flex justify-end q-pa-sm bg-sx-light-gray">
            <q-btn class="fs-08" icon="fas fa-check-circle" color="sx-dark-green" label="Update" @click="submit"></q-btn>
        </div>
    </div>

</template>

<script>
    import {ref, toRefs, computed} from "vue";
    import axios from "axios";
    import {Cookies, Notify} from "quasar";

    import OntologySelect from "@screenx/core/edit_project/UsergroupOntologySelect";
    import DialogHeader from "@screenx/core/components/DialogHeader";
    import {urls, hasKey} from "@screenx/core/utils";

    export default {
        components: {
            OntologySelect, DialogHeader
        },
        props: {
            group: Object,
        },
        setup(props){
            const {group} = toRefs(props);
            const dialog = ref(false);
            const _settings = ref(null);
            const errors = ref({});
            (async function(){
                const res = await axios.get(await urls("usergroup-settings", [group.value.id]));
                _settings.value = res.data.settings;

            })();

            const submitValue = computed(function(){
                const res = {};
                for(const {items} of Object.values(_settings.value)){
                    for(const {name, value} of items){
                        res[name] = value;
                    }
                }
                return res;
            });

            async function submit(){
                const fd = new FormData();
                fd.set("csrfmiddlewaretoken", Cookies.get("csrftoken"));
                fd.set("value", JSON.stringify(submitValue.value));
                errors.value = {};
                const res = await axios.post(await urls("usergroup-settings", [group.value.id]), fd);
                if(res.data.status){
                    Notify.create({
                        message: "Groups settings saved",
                        type: "positive",
                    });
                }
                else{
                    errors.value = res.data.errors;
                }
            }

            const settings = computed(function(){
                const res = {};
                if(_settings.value === null){
                    return null;
                }
                for(const section of Object.keys(_settings.value)){
                    const {label, items} = _settings.value[section];
                    res[section] = {label, items: []};
                    let c = 0;
                    for(const item of items){
                        const update = (function(section, index){
                            return function(val){
                                _settings.value[section].items[index].value = val;
                            }
                        })(section, c)
                        const props = {"onUpdate:modelValue": update};
                        if(hasKey(errors.value, item.name)){
                            props.error = true;
                            props.errorMessage = errors.value[item.name];
                        }
                        const i = {...item, props};
                        res[section].items.push(i);
                        c++;
                    }
                }
                return res;
            });

            return {
                dialog, settings, submit, errors
            }
        }
    }
</script>