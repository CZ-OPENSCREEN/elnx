<template>
    <div>
        <q-icon name="fas fa-plus" @click="prompt = true; role.user = null; role.role = preselected_role; role.organization = null;" />
        <q-dialog v-model="prompt">
            <q-card style="min-width: 350px">
                <q-card-section>
                  <div class="text-h6">Add {{label}}</div>
                </q-card-section>

                <q-card-section class="q-pt-none">
                    <q-select v-if="preselected_role === null" v-model="role.role" :options="options" label="Select role" ref="ref_role" stack-label />
                    <lazy-select label="User" :url="url" v-model="role.user" @update:modelValue="checkOrganization();" />
                    <lazy-select v-if="role.user" label="Organization" :url="organization_url" v-model="role.organization" :autoSelect="true" />
                </q-card-section>

                <q-card-actions align="right" class="text-primary">
                  <q-btn flat label="Cancel" v-close-popup />
                  <q-btn flat label="Confirm" @click="confirm()" v-close-popup />
                </q-card-actions>
            </q-card>
        </q-dialog>
    </div>
</template>

<script type="text/javascript">
import axios from "axios";
import LazySelect from "@screenx/core/components/LazySelect";

export default {

    props: {
        url: {
            type: String,
            default: "/api/users/"
        },
        label: {
            type: String,
            default: "collaboration"
        },
        preselected_role: {default: null},
    },
    emits: ['newItem'],
    components: {LazySelect},

    data() {
        const options = [
            {label: 'Supervisor', value: 'supervisor'},
            {label: 'Screener', value: 'screener'},
            {label: 'Chemist', value: 'chemist'},
            {label: 'Biologist', value: 'biologist'},
            {label: 'Other', value: 'other'},
        ];
        const role = {
                user: null,
                role: this.preselected_role,
                organization: null,
            };
        return {
            options: options,
            role: role,
            prompt: false,
        }
    },

    methods: {
        confirm() {
            this.$emit('newItem', {
                user: this.role.user,
                organization: this.role.organization,
                role:this.role.role.value?this.role.role.value:this.role.role
            });
        },
        checkOrganization() {
            if (this.role.user && this.role.organization) {
                for (const organization of this.role.user.organizations) {
                    if (organization == this.role.organization.id) {
                        return;
                    }
                }
            }
            this.role.organization=null;
        },
    },

    computed: {
        organization_url: function() {
            if (this.role.user) {
                return '/api/organizations/?user='+this.role.user.id;
            } else {
                return '/api/organizations/';
            }
        }
    }
}


</script>