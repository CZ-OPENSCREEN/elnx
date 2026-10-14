<template>
    <q-list>
        <template v-for="{label, items} in settings" :key="label">
            <q-item-label class="bg-primary text-white" header>{{label}}</q-item-label>
            <template v-for="i in items" :key="i.name">
                <q-item v-if="i.type == 'bool'" tag="label">
                    <q-item-section>
                        {{i.label}}
                    </q-item-section>
                    <q-item side>
                        <q-toggle v-bind="i.props"></q-toggle>
                    </q-item>
                </q-item>
                <q-item v-else-if="i.component">
                    <q-item-section>
                        <component v-bind="i.props" :is="components[i.component]"></component>
                    </q-item-section>
                </q-item>
                <!--q-item v-else-if="i.component" tag="label">
                    <q-item-section>
                        <component v-bind="i" :is="i.is"></component>
                    </q-item-section>
                </q-item-->
                <q-item v-else>
                    <q-item-section class="q-py-sm">
                        <q-select emit-value map-options v-bind="i.props" :label="i.label" v-if="i.choices" />
                        <q-input v-bind="i.props" :label="i.label" v-else />
                    </q-item-section>
                </q-item>
            </template>
        </template>
    </q-list>
</template>

<script>
    import {computed, toRefs, defineAsyncComponent} from "vue";
    import {hasKey, processGlobImport} from "../../utils.js";

    const hookSettings = processGlobImport(
        /\/packages\/(\w+)\/config\/userSettings\.js/,
        import.meta.glob("/packages/*/config/userSettings.js")
    );

    export function getFlatValue(data){
        const res = {};
        for(const {items} of Object.values(data)){
            for(const {name, value} of items){
                res[name] = value;
            }
        }
        return res;
    }

    export default {
        props: {
            modelValue: Object,
            errors: {
                type: Object,
                default(){
                    return {}
                }
            }
        },
        emits: ["update:modelValue"],
        setup(props){
            const {modelValue, errors} = toRefs(props);

            const components = {};

            const settings = computed(function(){
                const res = {};
                if(modelValue.value === null){
                    return null;
                }
                for(const section of Object.keys(modelValue.value)){
                    const {label, items} = modelValue.value[section];
                    res[section] = {label, items: []};
                    let c = 0;
                    for(const item of items){
                        if(item.component){

                            const {module: mdl, name} = item.component;
                            const cname = `${mdl}.${name}`;
                            if(!hasKey(components, cname)){
                                (function(cname, mdl, name){
                                    components[cname] = defineAsyncComponent(async function(){
                                        return (await hookSettings[mdl]()).default.components[name]();
                                    });
                                })(cname, mdl, name)
                            }
                            res[section].items.push({
                                component: cname,
                                props: item.props,
                            });
                        }
                        else{
                            const update = (function(section, index){
                                return function(val){
                                    modelValue.value[section].items[index].value = val;
                                }
                            })(section, c)
                            const props = {
                                "onUpdate:modelValue": update,
                                modelValue: item.value,
                            };
                            if(hasKey(errors.value, item.name)){
                                props.error = true;
                                props.errorMessage = errors.value[item.name];
                            }
                            if(item.choices){
                                const opts = [];
                                for(const ch of item.choices){
                                    const opt = {label: ch[1], value: ch[0]};
                                    // if(item.value == ch[0]){
                                    //     props.modelValue = opt;
                                    // }
                                    opts.push(opt);
                                }
                                props.options = opts;
                                if(item.type == "list"){
                                    props.multiple = true;
                                    props.useChips = true;
                                    props.optionsSelectedClass = "text-accent";
                                }
                            }
                            const i = {...item, props};
                            res[section].items.push(i);
                        }
                        c++;
                    }
                }
                return res;
            });

            const flatValue = computed(function(){
                return getFlatValue(settings.value);
            });

            return {
                settings, flatValue, getFlatValue, components
            }
        }
    }
</script>
