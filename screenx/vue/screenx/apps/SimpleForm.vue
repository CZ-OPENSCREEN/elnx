<template>
    <screenx-template :pageClasses="[]">
        <template #page>
            <div class="flex justify-center q-py-xl q-px-md">
                <div style="width: clamp(300px, 100%, 450px)">
                    <component v-bind="$attrs" :label="label" :sub-label="subLabel" :icon="icon" :is="header" />
                    <q-card class="sx-form q-pa-md">
                        <component v-bind="$attrs" :is="form" />
                    </q-card>
                </div>
            </div>
        </template>
    </screenx-template>
</template>

<script>
    import {toRefs, defineAsyncComponent} from "vue";
    import {getSettings} from "../utils.js";

    // import ScreenxTemplate from "/src/ScreenxTemplate.vue";
    // import sf from "@screenx/core/config/simpleForms";

    export default {
        // components: {ScreenxTemplate},
        props: ["label", "subLabel", "component"],
        setup(props, {attrs}){
            const {component} = toRefs(props);
            const settings = getSettings();
            const form = defineAsyncComponent(()=>settings.simpleForms.components[component.value]);
            const header = defineAsyncComponent(()=>settings.simpleForms.header);
            return {
                // screenxIcon: require("/src/assets/img/screenx-icon.svg"),
                icon: settings.simpleForms.icon,
                // form: sf[component.value],
                form, header
            }
        }
    }
</script>