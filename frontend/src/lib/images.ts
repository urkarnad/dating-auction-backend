// Chrome and Firefox don't count HEIC, the format of iPhone and Mac photos, as image/*, so it is
// greyed out in the file dialog. Safari does, and naming HEIC there makes it turn other photos into HEIC.
const isSafari =
	typeof navigator !== 'undefined' &&
	/AppleWebKit/.test(navigator.userAgent) &&
	!/Chrome\//.test(navigator.userAgent);

export const IMAGE_ACCEPT = isSafari ? 'image/*' : 'image/*,image/heic,image/heif,.heic,.heif';
