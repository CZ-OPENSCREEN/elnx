<template>
    <q-card class="project sx-object">
        <div class="sx-object-header">
            <a :href="object.detail_url" class="left sx-id">
                ID<div class="sx-id-spacer"></div>{{ object.id }}
            </a>
            <div class="right">
                <slot name="actions"></slot>
            </div>
        </div>

        <div class="sx-table">
            <div class="sx-row">
                <div class="sx-label">Name</div>
                <div class="sx-value"><div class="sx-badge bg-sx-dark-green">{{object._label}}</div></div>
            </div>
            <div class="sx-row">
                <div class="sx-label">Full Name</div>
                <div class="sx-value fs-07">{{object.name}}</div>
            </div>
            <div class="sx-row">
                <div class="sx-label">Description</div>
                <div class="sx-value">{{object.description}}</div>
            </div>
            
            <div class="sx-row">
                <div class="sx-label">Supervisors</div>
                <div class="sx-value">
                    <div v-for="s in supervisors" v-bind:key="'supervisor-' + s.id">
                        <span v-if="s.last_name && s.first_name">{{ s.last_name }}, {{ s.first_name }}</span>
                        <span v-else>{{ s.username }}</span>
                    </div>
                </div>
            </div>
            
            <div class="sx-row">
                <div class="sx-label">Users</div>
                <div class="sx-value">
                    <div v-for="s in screeners" v-bind:key="'screener-' + s.id">
                        <span v-if="s.last_name && s.first_name">{{ s.last_name }}, {{ s.first_name }}</span>
                        <span v-else>{{ s.username }}</span>
                    </div>
                </div>
            </div>

            <div class="sx-row">
                <div class="sx-label">Created</div>
                <div class="sx-value">{{object.created}}</div>
            </div>
            <div class="sx-row">
                <div class="sx-label">Modified</div>
                <div class="sx-value">{{object.modified}}</div>
            </div>
             
        </div>
    </q-card>
</template>

<style>
    #objects[data-model='project']{
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(min(100%, 350px), 1fr));
    }
</style>

<style scoped>
</style>

<script>
    import { ref } from 'vue';

    // import {urls} from "@screenx/core/utils.js";
    // import ObjectActions from "@screenx/core/components/browse/ObjectActions.vue";

    const icon = require("@screenx/core/assets/img/icons/project_icon_dark.svg")

    export default {
        props: ["object", "labels"],
        // components: {ObjectActions},
        setup(props) {
            const supervisors = ref([]);
            const screeners = ref([]);

            props.object.roles.forEach(role => {
                if (role.role=="supervisor") {
                    supervisors.value.push(role.user);
                } else if (role.role=="researcher") {
                    screeners.value.push(role.user);
                }

            });

            return {
                supervisors,
                screeners,
                // hrefEdit
            }
        },

        data() {
            return {
                fields: ["Descrition"],
                icon,
            }
        },
    }
</script>
