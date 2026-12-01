<template>
    <form ref="formRef" @submit="submit" action="" method="POST" novalidate class="sx-form q-my-lg">
        <div class="d-grid grid-gap-15 sx-form-section form">

            <q-input v-bind="fields.name"></q-input>
            <model-autocomplete ref="mSelect" v-bind="fields.manufacturer">
                <template #after>
                    <q-btn @click="addManufacturer" color="positive" icon="sym_o_add"></q-btn>
                </template>
            </model-autocomplete>
            <model-autocomplete v-bind="fields.group" readonly class="q-field--disabled" />
            <model-autocomplete v-bind="fields.groups" :prefilter-exclude="{pk: gid}" :options-sort="sortOptions"/>
            <div>
                <q-toggle v-bind="fields.in_service"></q-toggle>
            </div>
        </div>
        <div class="flex justify-end">
            <q-btn size="lg" type="submit" label="submit" color="primary" class="q-mt-lg" :loading="loading"></q-btn>
        </div>
        <q-dialog v-model="dialog">
            <q-card>
                <dialog-header>Add new manufacturer</dialog-header>
                <q-card-section>
                    <edit-object no-success @success="mAdded" v-bind="amData"></edit-object>
                </q-card-section>
            </q-card>
        </q-dialog>
    </form>
</template>

<style scoped>
    .form{
        border-top: solid gray 1px;
    }
</style>

<script>
import {toRefs, ref, inject} from "vue";
import {form as djForm} from "@maddogcz/djangoforms";
import {editFormSubmit} from "@screenx/core/components/forms/composables"
import ModelAutocomplete from "@screenx/core/components/forms/ModelAutocomplete.vue";
import DialogHeader from "@screenx/core/components/DialogHeader.vue";
import EditObject from "@screenx/core/components/forms/EditObject.vue";
import initData from "@screenx/core/initData";
import {urls, keySort} from "@screenx/core/utils";

export default{
    props: ["form", "objectId", "urlCreate", "urlEdit"],
    emits: ["success"],
    components: {ModelAutocomplete, DialogHeader, EditObject},
    setup(props, {emit, attrs}){
        const {form, objectId, urlCreate, urlEdit} = toRefs(props);
        const formRef = ref(null);
        const mSelect = ref(null);
        const gid = inject("groupId")

        const {errors, data, fieldsCfg} = djForm(form);
        data.value.group = gid;
        const {submit, loading} = editFormSubmit(objectId, formRef, urlCreate, urlEdit, emit, errors, {value: true});
        // const {fieldsCfg} = toRefs(props);
        const dialog = ref(false);

        const amData = ref(null);
        async function addManufacturer(){
            amData.value = await initData(await urls("manufacturers:add"));
            dialog.value = true;
        }

        function mAdded(evt){
            dialog.value = false;
            mSelect.value.refreshLocalOptions();
        }

        const sortOptions = keySort(function(opt){
            return opt.label;
        });

        return {
            formRef, fields: fieldsCfg(), loading, submit, dialog, addManufacturer, amData, mAdded, mSelect, gid, sortOptions
        }
    }
}
</script>
