<template>
    <screenx-template :pageClasses="[]">
        <template #page>
            <div class="flex justify-center q-py-xl q-px-md">
                <div style="width: clamp(300px, 100%, 450px)">
                    <div class="fw-600 fs-15 flex items-center grid-gap-025">
                        <img height="24" :src="screenxIcon" />
                        {{label}}
                    </div>
                    <q-card class="sx-form q-pa-md">
                        <component v-bind="$attrs" :is="form" />
                    </q-card>
                </div>
            </div>
        </template>
    </screenx-template>
</template>

<script>
    import {toRefs} from "vue";

    // import ScreenxTemplate from "/src/ScreenxTemplate";
    import sf from "@screenx/core/config/simpleForms";

    export default {
        // components: {ScreenxTemplate},
        props: ["label", "component"],
        setup(props, {attrs}){
            const {component} = toRefs(props);
            return {
                screenxIcon: require("/src/assets/img/screenx-icon.svg"),
                form: sf[component.value],
            }
        }
    }
</script>