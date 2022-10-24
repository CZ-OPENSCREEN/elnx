<template>
    <div fit>
        <div class="text-h6">{{modelValue.label}}</div>
        <div>
            <i v-if="modelValue.nodeid" v-html="modelValue.nodeid"></i>
        </div>
        <div :key="name" v-for="value, name in modelValue.props">
            <div class="text-weight-bold">
                {{name}}
            </div>
            <p v-html="value[0]"></p>
        </div>
    </div>
</template>

<script type="text/javascript">
    
    export default {
        props: ["modelValue"],

        setup(props, context) {
            return {};
        }
    }
</script>