<template>
    <q-page-sticky position="bottom-right" :offset="[18, 18]" class="container">
        <div class="q-gutter-sm flex">
            <transition-group
                appear
                enter-active-class="animated fadeIn"
                leave-active-class="animated fadeOut"
            >
                <async-tasks class="fab-transparent" key="async-tasks"></async-tasks>
                <template v-for="{key, props} in fabs">
                    <template v-if="fabComponents[key] !== undefined">
                            <component
                                :is="fabComponents[key]"
                                v-if="props.show"
                                v-bind="props.props" :key="key"
                            />
                    </template>
                    <template v-else>
                            <q-btn :key="key" v-if="props.show" fab v-bind="props.props">
                                <q-badge v-if="props.badge" floating v-bind="props.badge.props">{{props.badge.value ?? ""}}</q-badge>
                                <q-tooltip style="white-space: nowrap;" v-if="props.tooltip">{{props.tooltip}}</q-tooltip>
                            </q-btn>
                    </template>
                </template>
            </transition-group>
        </div>
    </q-page-sticky>
</template>

<style scoped>
    .fab-transparent{
        opacity: 50%;
        transition: opacity 0.5s;
    }

    .fab-transparent:hover{
        opacity: 100%;
    }

    .container{
        z-index: 3001;
    }

</style>

<script>
    import {inject} from "vue";
    import AsyncTasks from '@screenx/core/components/asyncTasks.vue';

    export default {
        props: ["fabs", "fabComponents"],
        components: {AsyncTasks},
        setup(){
            const {fabs, fabComponents} = inject("fab");
            return {fabs, fabComponents};
        }
    }
</script>