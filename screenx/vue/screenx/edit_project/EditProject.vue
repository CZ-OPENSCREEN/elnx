<template>
    <screenx-template>
        <template #page>
            <edit-project-form :objectId="objectId" @success="onSuccess" @cancel="onCancel" v-bind="$attrs">
                <template v-for="slotName in Object.keys($slots)" v-slot:[slotName]="scope">
                    <slot :name="slotName" v-bind="scope || {}"/>
                </template>
            </edit-project-form>
        </template>
    </screenx-template>
</template>

<script>
    import {toRefs} from "vue";
    import {urls} from "@screenx/core/utils.js";
    // import ScreenxTemplate from "/src/ScreenxTemplate.vue";

    import EditProjectForm from "./EditProjectForm.vue";
    export default {
        components: {
            // ScreenxTemplate,
            EditProjectForm
        },
        props: ["objectId", "appNamespace"],
        setup(props){
            const {objectId, appNamespace} = toRefs(props);
            return {
                onSuccess(url){
                    window.location = url;
                },
                async onCancel(){
                    const url = (
                        await (objectId.value ? urls(`${appNamespace.value}:detail`, [objectId.value]) : urls(`${appNamespace.value}:browse`))
                    )
                    window.location = url;
                }
            }
        }
    }
</script>