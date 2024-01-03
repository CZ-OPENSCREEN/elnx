<template>
    <screenx-template>
        <template #page>
            <edit-project-form :objectId="objectId" @success="onSuccess" @cancel="onCancel" v-bind="$attrs"></edit-project-form>
        </template>
    </screenx-template>
</template>

<script>
    import {toRefs} from "vue";
    import {urls} from "@screenx/core/utils";
    // import ScreenxTemplate from "/src/ScreenxTemplate";

    import EditProjectForm from "./EditProjectForm";
    export default {
        components: {
            // ScreenxTemplate,
            EditProjectForm
        },
        props: ["objectId"],
        setup(props){
            const {objectId} = toRefs(props);
            return {
                onSuccess(url){
                    window.location = url;
                },
                async onCancel(){
                    const url = (
                        await (objectId.value ? urls("projects:detail", [objectId.value]) : urls("projects:browse"))
                    )
                    window.location = url;
                }
            }
        }
    }
</script>