<template>
	<q-chip class="ellipsis">
		<a target="_blank" :href="href(data)" v-if="data.value">{{data.label}}</a>
		<template v-else>{{data.label}}</template>
		<q-tooltip v-if="data.label.length >= 20">{{data.label}}</q-tooltip>
	</q-chip>
</template>

<script>
	import {serviceTermHref} from "@screenx/ontology/components/composables";

	export default {
		props: ["data"],
		setup(props){
			return {
				href: serviceTermHref
			}
		}
	}
</script>
