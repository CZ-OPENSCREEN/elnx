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
    import {toRefs, defineAsyncComponent, inject} from "vue";

    export default {
        props: ["label", "subLabel", "component"],
        setup(props, {attrs}){
            const {component} = toRefs(props);
            const sfs = inject("simpleForms");
            const form = defineAsyncComponent(()=>sfs.components[component.value]());
            const header = defineAsyncComponent(()=>sfs.header());
            return {
                icon: sfs.icon,
                form, header
            }
        }
    }
</script>
